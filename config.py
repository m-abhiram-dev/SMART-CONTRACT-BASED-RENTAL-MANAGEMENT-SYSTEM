from pathlib import Path
import os

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")
DB_PATH = Path(os.getenv("SMARTRENT_DB", BASE_DIR / "data" / "smartrent.sqlite3"))
ASSETS_DIR = BASE_DIR / "assets"
APP_TITLE = "SmartRent"
CHAIN_RPC_URL = os.getenv("CHAIN_RPC_URL", "")
FACTORY_ADDRESS = os.getenv("FACTORY_ADDRESS", "")
