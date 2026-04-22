from cryptography.fernet import Fernet
import os

key = Fernet.generate_key()
key_str = key.decode()

files_to_update = ["app.py", "encrypt_files.py"]

for filename in files_to_update:
    if os.path.exists(filename):
        with open(filename, "r") as f:
            content = f.read()
        
        # This is a bit brittle, but should work for our current files
        import re
        new_content = re.sub(r'FERNET_KEY = b".*?"', f'FERNET_KEY = b"{key_str}"', content)
        
        with open(filename, "w") as f:
            f.write(new_content)
        print(f"Updated {filename} with new key.")
    else:
        print(f"File {filename} not found.")
