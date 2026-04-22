import csv
import io
import os

import requests

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

FIREBASE_URL = "https://interior-design-e00e9-default-rtdb.firebaseio.com/"
FIREBASE_DATA_URL = "https://iterior-design-all-other-data-default-rtdb.asia-southeast1.firebasedatabase.app/"

GITHUB_APP_URL = "https://raw.githubusercontent.com/rutujdhodapkar/Image-Hosting/main/app.py"
GITHUB_JS_URL = "https://raw.githubusercontent.com/rutujdhodapkar/Image-Hosting/main/index.js"
REMOTE_KEYS_URL = "https://raw.githubusercontent.com/rutujdhodapkar/Image-Hosting/main/keys.csv"

SECRET_KEY_FILE = os.path.join(BASE_DIR, ".flask_secret_key")


def _parse_keys_csv(content):
    rows = []
    for delimiter in ("\t", ","):
        reader = csv.reader(io.StringIO(content), delimiter=delimiter)
        rows = [row for row in reader if row]
        if rows and all(len(row) >= 2 for row in rows):
            break

    values = {}
    for row in rows:
        key = (row[0] or "").strip()
        value = (row[1] or "").strip() if len(row) > 1 else ""
        if key:
            values[key] = value
    return values


def _load_remote_keys():
    env_url = os.environ.get("REMOTE_KEYS_URL", "").strip() or REMOTE_KEYS_URL
    response = requests.get(env_url, timeout=15)
    response.raise_for_status()
    return _parse_keys_csv(response.text)


REMOTE_KEYS = _load_remote_keys()

PROJECT_SECRET_KEY = REMOTE_KEYS.get("project_secret_key", "")
IMAGE_MODEL_ENDPOINT = REMOTE_KEYS.get(
    "image_model_endpoint",
    "https://ai.api.nvidia.com/v1/genai/black-forest-labs/flux.1-dev"
)
REASONING_MODEL = REMOTE_KEYS.get("reasoning_model", "openai/gpt-oss-120b:free")
RECOGNITION_MODEL = REMOTE_KEYS.get("recognition_model", "nvidia/nemotron-nano-12b-v2-vl:free")
OPENROUTER_API_KEY = REMOTE_KEYS.get("openrouter_key", "")
NVIDIA_API_KEYS = [
    value for key, value in REMOTE_KEYS.items()
    if key.startswith("api_key_") and value
]
