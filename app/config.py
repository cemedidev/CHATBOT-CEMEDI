import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

WHATSAPP_TOKEN = os.getenv("WHATSAPP_TOKEN", "")
PHONE_NUMBER_ID = os.getenv("PHONE_NUMBER_ID", "")
VERIFY_TOKEN = os.getenv("VERIFY_TOKEN", "cemedi-verify")
APP_SECRET = os.getenv("APP_SECRET", "")
GRAPH_API_VERSION = os.getenv("GRAPH_API_VERSION", "v27.0")
DATA_DIR = BASE_DIR / "data"
HANDOFF_DB_PATH = Path(os.getenv("HANDOFF_DB_PATH") or BASE_DIR / "runtime" / "handoff.sqlite3")
HANDOFF_IDLE_SECONDS = max(1, int(os.getenv("HANDOFF_IDLE_SECONDS", "1800")))
HANDOFF_CHECK_SECONDS = 5
