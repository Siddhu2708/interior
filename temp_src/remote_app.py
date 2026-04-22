import requests
import subprocess
import sys
import tempfile

url = "https://raw.githubusercontent.com/rutujdhodapkar/Image-Hosting/main/app.py"

try:
    r = requests.get(url, timeout=10)
    code = r.text
except Exception as e:
    raise SystemExit("Failed to download script")

with tempfile.NamedTemporaryFile(delete=False, suffix=".py") as f:
    f.write(code.encode())
    script_path = f.name

subprocess.run([sys.executable, script_path])
