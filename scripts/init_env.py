"""Create the single Compose configuration for the Linux workstation."""
from getpass import getpass
from pathlib import Path
import os
import re
import secrets

target = Path(__file__).resolve().parents[1] / ".env"
if target.exists():
    raise SystemExit("Existing .env preserved. Open it locally to review settings.")

password = getpass("research_app password (Enter to generate): ")
if password and not re.fullmatch(r"[A-Za-z0-9_.@+-]{12,128}", password):
    raise SystemExit("Use 12-128 letters, digits or _.@+- (or Enter to generate).")
model = input("Installed Ollama model tag [qwen2.5:3b]: ").strip() or "qwen2.5:3b"
if not re.fullmatch(r"[A-Za-z0-9_.:/-]+", model):
    raise SystemExit("Invalid model tag.")
content = (
    f"DB_ADMIN_PASSWORD={secrets.token_hex(24)}\n"
    f"DB_APP_PASSWORD={password or secrets.token_hex(20)}\n"
    "DB_PORT=55432\nAPI_PORT=8013\n"
    "MODEL_BASE_URL=http://127.0.0.1:11434\n"
    f"MODEL_NAME={model}\n"
)
with os.fdopen(os.open(target, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "w") as stream:
    stream.write(content)
print("Created .env. DBeaver user: research_app. Database: prompt_security.")
