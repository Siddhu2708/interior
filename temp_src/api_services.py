import requests
from requests.exceptions import SSLError, RequestException
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from datetime import datetime
import threading
import uuid
import json
import os

from prompts import build_exterior_prompt
from image_api import REASONING_MODEL, RECOGNITION_MODEL, OPENROUTER_ENDPOINT, OPENROUTER_API_KEY

FIREBASE_URL = "https://interior-design-e00e9-default-rtdb.firebaseio.com/"
FIREBASE_DATA_URL = "https://iterior-design-all-other-data-default-rtdb.asia-southeast1.firebasedatabase.app/"

firebase_session = requests.Session()
retries = Retry(total=5, backoff_factor=1, status_forcelist=[500, 502, 503, 504])
firebase_session.mount('https://', HTTPAdapter(max_retries=retries))

def sync_data_to_firebase(path, data):
    def _sync():
        try:
            url = f"{FIREBASE_DATA_URL}{path}"
            firebase_session.post(url, json=data, timeout=10)
        except Exception as e:
            print(f"Failed to sync data to {url}: {e}")
    threading.Thread(target=_sync, daemon=True).start()

def sync_data_to_firebase_put(path, data):
    try:
        url = f"{FIREBASE_DATA_URL}{path}"
        firebase_session.put(url, json=data, timeout=10)
    except Exception as e:
        print(f"Failed to sync data to {url}: {e}")

def log_auth_event(user_id, email, event_type, remote_addr):
    try:
        log_data = {
            "timestamp": datetime.now().isoformat(),
            "user_id": user_id,
            "email": email,
            "event_type": event_type,
            "ip_address": remote_addr
        }
        sync_data_to_firebase("logs/auth.json", log_data)
    except Exception as e:
        print(f"Logging error: {e}")

def load_users():
    try:
        response = firebase_session.get(FIREBASE_URL + "users.json", timeout=10)
        if response.status_code == 200:
            data = response.json()
            if data is None:
                return []
            if isinstance(data, list):
                users = [u for u in data if u is not None]
            else:
                users = list(data.values())
            
            modified = False
            for u in users:
                if 'id' not in u:
                    u['id'] = str(uuid.uuid4())
                    modified = True
            if modified:
                save_users(users)
            return users
        return []
    except Exception as e:
        print(f"Firebase load error: {e}")
        return []

def save_users(users):
    try:
        firebase_session.put(FIREBASE_URL + "users.json", json=users, timeout=10)
    except Exception as e:
        print(f"Firebase save error: {e}")

def generate_reasoned_exterior_prompt(data, view_name):
    style = data.get("style", "Modern")
    theme = data.get("theme", "Contemporary")
    colors = data.get("colors", [])
    extra_elements = data.get("extra_elements", "").strip()
    floors = data.get("floors", [])
    
    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json"
    }

    floor_count = len(floors) or 1
    if floor_count == 1:
        floor_instruction = "The house MUST be a STRICTLY SINGLE-STORY bungalow. ABSOLUTELY NO second floor or upper levels."
    else:
        floor_instruction = f"The house must have EXACTLY {floor_count} floors."

    user_query = (
        f"Generate a professional, highly detailed architectural image generation prompt for a {view_name} view. "
        f"{floor_instruction} "
        f"Style: {style}, Theme: {theme}, Colors: {', '.join(colors) if colors else 'neutral'}, Extra Elements: {extra_elements}. "
        "The prompt should be photorealistic, 8k, luxury architectural photography style. "
        "Output ONLY the final prompt string, no other text."
    )

    payload = {
        "model": REASONING_MODEL,
        "messages": [{"role": "user", "content": user_query}],
        "temperature": 0.5
    }

    try:
        resp = requests.post(OPENROUTER_ENDPOINT, headers=headers, json=payload, timeout=25)
        if resp.status_code == 200:
            prompt = resp.json()["choices"][0]["message"]["content"].strip()
            if prompt.startswith('"') and prompt.endswith('"'):
                prompt = prompt[1:-1]
            return prompt
    except Exception as e:
        print(f"Reasoning prompt error: {e}")
    
    return build_exterior_prompt(data, view_name)

def call_openrouter_recognition(image_b64):
    if not image_b64.startswith("data:image"):
        image_b64 = f"data:image/png;base64,{image_b64}"

    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json"
    }

    system_prompt = (
        "You are an expert architectural assistant. Look at the provided 2D floorplan image "
        "and extract the rooms and their dimensions (if visible). "
        "For each room, you must also infer or suggest appropriate styles, colors, and furniture. "
        "You MUST output ONLY a pure JSON object, with no markdown formatting or backticks. "
        "The JSON strictly follow this structure: "
        '{"floors": [{"name": "Ground Floor", "rooms": [{"type": "Living Room", "name": "Main Lounge", "dimensions": {"w": 20, "l": 15}, "styles": ["Modern"], "colors": ["White", "Grey"], "furniture": ["Sofa", "Coffee Table"]}]}]}'
    )

    payload = {
        "model": RECOGNITION_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": "Extract the rooms and dimensions from this floorplan into the requested JSON format."},
                    {"type": "image_url", "image_url": {"url": image_b64}}
                ]
            }
        ],
        "temperature": 0.2
    }

    resp = requests.post(OPENROUTER_ENDPOINT, headers=headers, json=payload, timeout=30)
    if resp.status_code == 200:
        result = resp.json()
        content = result["choices"][0]["message"]["content"].strip()
        
        if content.startswith("```json"):
            content = content[7:]
        if content.startswith("```"):
            content = content[3:]
        if content.endswith("```"):
            content = content[:-3]
            
        content = content.strip()
        parsed_json = json.loads(content)
        
        if "floors" in parsed_json:
            for floor in parsed_json["floors"]:
                if "rooms" in floor:
                    for room in floor["rooms"]:
                        if "styles" not in room or not isinstance(room["styles"], list):
                            room["styles"] = room.get("styles", ["Modern"]) if isinstance(room.get("styles"), list) else ["Modern"]
                        if "colors" not in room or not isinstance(room["colors"], list):
                            room["colors"] = []
                        if "furniture" not in room or not isinstance(room["furniture"], list):
                            room["furniture"] = []
                        if "dimensions" not in room:
                            room["dimensions"] = {"w": "", "l": "", "h": ""}
                        if "name" not in room:
                            room["name"] = room.get("type", "Room")

        return parsed_json
    else:
        raise Exception(f"OpenRouter API Error: {resp.text}")
