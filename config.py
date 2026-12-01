"""Project configuration."""
from pathlib import Path
import os

PROJECT_DIR = Path(__file__).resolve().parent
DATA_DIR = PROJECT_DIR / "data"
CHARTS_DIR = PROJECT_DIR / "charts"
STATIC_DIR = PROJECT_DIR / "static"

DB_PATH = Path(os.environ.get("VELIB_DB_PATH", DATA_DIR / "velib.db"))

BASE_FEED_URL = (
    "https://velib-metropole-opendata.smovengo.cloud/"
    "opendata/Velib_Metropole"
)
STATION_INFORMATION_URL = f"{BASE_FEED_URL}/station_information.json"
STATION_STATUS_URL = f"{BASE_FEED_URL}/station_status.json"
REQUEST_TIMEOUT_SECONDS = 25
LOW_AVAILABILITY_THRESHOLD = 2
DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8000
USER_AGENT = "ParisVelibMobilityAnalytics/1.0 (educational project)"
