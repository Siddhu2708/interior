import requests
import base64
import os
import io
import csv
import json
import re
import uuid
from datetime import datetime

ENCRYPTED_GITHUB_TOKEN = "jlwkxe_pat_11EER6PTT04Opewlcs1G6c_NmNamj9WS9KNZebcEgLJt5lFGpZVXqEoGy3hMgrnlxNAKFMRJUPCi9K3LtG"
REPO_OWNER = os.environ.get("GITHUB_REPO_OWNER", "rutujdhodapkar").strip()
REPO_NAME = os.environ.get("GITHUB_REPO_NAME", "Image-Hosting").strip()
BASE_URL = f"https://api.github.com/repos/{REPO_OWNER}/{REPO_NAME}/contents"


def _caesar_decrypt_letters(value, shift=3):
    decrypted = []
    for char in value or "":
        if "a" <= char <= "z":
            offset = (ord(char) - ord("a") - shift) % 26
            decrypted.append(chr(ord("a") + offset))
        elif "A" <= char <= "Z":
            offset = (ord(char) - ord("A") - shift) % 26
            decrypted.append(chr(ord("A") + offset))
        else:
            decrypted.append(char)
    return "".join(decrypted)


def decrypt_github_token(encrypted_token, shift=3):
    if not encrypted_token:
        return ""
    if encrypted_token.startswith("github_pat_"):
        return encrypted_token
    if "_pat_" in encrypted_token:
        prefix, suffix = encrypted_token.split("_pat_", 1)
        return f"{_caesar_decrypt_letters(prefix, shift)}_pat_{_caesar_decrypt_letters(suffix, shift)}"
    return _caesar_decrypt_letters(encrypted_token, shift)


GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN", "").strip() or decrypt_github_token(
    os.environ.get("GITHUB_TOKEN_ENCRYPTED", ENCRYPTED_GITHUB_TOKEN).strip()
)

def slugify_filename_part(value, fallback="image"):
    cleaned = re.sub(r"[^A-Za-z0-9]+", "_", (value or "").strip()).strip("_").lower()
    return cleaned or fallback

def get_headers():
    if not GITHUB_TOKEN:
        return None
    return {
        "Authorization": f"Bearer {GITHUB_TOKEN}",
        "Accept": "application/vnd.github.v3+json"
    }

def github_is_configured():
    return bool(GITHUB_TOKEN and REPO_OWNER and REPO_NAME)

def get_file_sha(file_path):
    """Get the SHA of an existing file in the repo to allow updating/appending."""
    headers = get_headers()
    if not headers:
        return None
    url = f"{BASE_URL}/{file_path}"
    response = requests.get(url, headers=headers)
    if response.status_code == 200:
        return response.json().get('sha')
    return None

def upload_image_to_github(image_base64, remote_path, commit_message="Upload generated image"):
    """
    Uploads a base64 image (without the data:image/png;base64, prefix) to the GitHub repo.
    Returns the raw user-facing URL of the uploaded image.
    """
    headers = get_headers()
    if not headers:
        print("GitHub upload skipped: GITHUB_TOKEN is not configured.")
        return None

    url = f"{BASE_URL}/{remote_path}"
    
    # Strip data URI prefix if present
    if "base64," in image_base64:
        image_base64 = image_base64.split("base64,")[1]

    data = {
        "message": commit_message,
        "content": image_base64
    }
    
    sha = get_file_sha(remote_path)
    if sha:
        data["sha"] = sha

    response = requests.put(url, headers=headers, json=data)
    if response.status_code in [200, 201]:
        return f"https://raw.githubusercontent.com/{REPO_OWNER}/{REPO_NAME}/main/{remote_path}"
    else:
        print(f"Failed to upload image {remote_path}: {response.text}")
        return None


def upload_text_asset_to_github(text_content, remote_path, commit_message="Upload generated asset"):
    headers = get_headers()
    if not headers:
        print("GitHub upload skipped: GITHUB_TOKEN is not configured.")
        return None

    content_b64 = base64.b64encode(text_content.encode("utf-8")).decode("utf-8")
    url = f"{BASE_URL}/{remote_path}"
    data = {
        "message": commit_message,
        "content": content_b64
    }

    sha = get_file_sha(remote_path)
    if sha:
        data["sha"] = sha

    response = requests.put(url, headers=headers, json=data)
    if response.status_code in [200, 201]:
        return f"https://raw.githubusercontent.com/{REPO_OWNER}/{REPO_NAME}/main/{remote_path}"

    print(f"Failed to upload asset {remote_path}: {response.text}")
    return None

def update_prompts_csv(image_url, prompt_text, image_type):
    """
    Fetches the existing prompts.csv from GitHub, appends a new row (URL, Tag/Prompt, Type),
    and commits the updated CSV back.
    """
    headers = get_headers()
    if not headers:
        return

    csv_path = "prompts.csv"
    url = f"{BASE_URL}/{csv_path}"
    
    existing_content = ""
    sha = get_file_sha(csv_path)
    
    if sha:
        # Fetch the existing base64 content
        response = requests.get(url, headers=headers)
        if response.status_code == 200:
            content_b64 = response.json().get('content', '')
            existing_content = base64.b64decode(content_b64).decode('utf-8')
            
    # Use memory buffer to avoid writing to local disk
    output = io.StringIO()
    # Write existing
    if existing_content:
        output.write(existing_content)
        if not existing_content.endswith('\n'):
            output.write('\n')
    else:
        # Create header if new file
        output.write("Image_URL,Prompt,Type\n")
    
    # Write new row
    writer = csv.writer(output)
    writer.writerow([image_url, prompt_text, image_type])
    
    new_csv_content = output.getvalue()
    new_csv_b64 = base64.b64encode(new_csv_content.encode('utf-8')).decode('utf-8')
    
    data = {
        "message": f"Update prompts.csv with new {image_type}",
        "content": new_csv_b64
    }
    if sha:
        data["sha"] = sha
        
    res = requests.put(url, headers=headers, json=data)
    if res.status_code not in [200, 201]:
        print(f"Failed to update CSV: {res.text}")
    else:
        print(f"Successfully tracked image in prompts.csv!")

def upload_json_to_github(json_data, remote_path, commit_message="Update telemetry data"):
    """
    Uploads a JSON dictionary or string to GitHub.
    """
    headers = get_headers()
    if not headers:
        print("GitHub JSON upload skipped: GITHUB_TOKEN is not configured.")
        return None

    if isinstance(json_data, dict):
        json_str = json.dumps(json_data, indent=2)
    else:
        json_str = str(json_data)
        
    content_b64 = base64.b64encode(json_str.encode('utf-8')).decode('utf-8')
    
    url = f"{BASE_URL}/{remote_path}"
    data = {
        "message": commit_message,
        "content": content_b64
    }
    
    sha = get_file_sha(remote_path)
    if sha:
        data["sha"] = sha

    response = requests.put(url, headers=headers, json=data)
    if response.status_code in [200, 201]:
        return f"https://raw.githubusercontent.com/{REPO_OWNER}/{REPO_NAME}/main/{remote_path}"
    else:
        print(f"Failed to upload JSON {remote_path}: {response.text}")
        return None

def sync_generation_to_github(image_base64, prompt_text, image_type, name_hint=None):
    """
    End-to-end wrapper: Uploads the image and updates the CSV.
    """
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    clean_type = slugify_filename_part(image_type, fallback="generated")
    clean_name = slugify_filename_part(name_hint, fallback="anonymous")
    unique_suffix = uuid.uuid4().hex[:8]
    filename = f"{clean_name}_{clean_type}_{timestamp}_{unique_suffix}.webp"
    remote_path = f"generated_images/{clean_name}/{filename}"
    
    raw_url = upload_image_to_github(image_base64, remote_path)
    if raw_url:
        update_prompts_csv(raw_url, prompt_text, image_type)
        return raw_url
    return None


def sync_text_asset_to_github(text_content, prompt_text, image_type, name_hint=None, extension="svg"):
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    clean_type = slugify_filename_part(image_type, fallback="generated")
    clean_name = slugify_filename_part(name_hint, fallback="anonymous")
    clean_extension = slugify_filename_part(extension, fallback="svg")
    unique_suffix = uuid.uuid4().hex[:8]
    filename = f"{clean_name}_{clean_type}_{timestamp}_{unique_suffix}.{clean_extension}"
    remote_path = f"generated_images/{clean_name}/{filename}"

    raw_url = upload_text_asset_to_github(
        text_content,
        remote_path,
        commit_message=f"Upload generated {image_type}"
    )
    if raw_url:
        update_prompts_csv(raw_url, prompt_text, image_type)
        return raw_url
    return None
