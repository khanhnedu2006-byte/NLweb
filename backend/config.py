from pathlib import Path
import os
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

def settings():
    return {
        "key": os.getenv("FPT_API_KEY", "").strip(),
        "base": os.getenv("FPT_BASE_URL", "https://mkp-api.fptcloud.com").strip().rstrip("/"),
        "model": os.getenv("FPT_MODEL", "gemma-4-31B-it").strip(),
        "access": os.getenv("DEMO_ACCESS_TOKEN", "").strip(),
    }
