# rss_fetcher/config.py
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

DB_PATH = DATA_DIR / "rss_items.sqlite3"

DEBUG = True

HTTP_TIMEOUT = 10

USER_AGENT = "tito-autoposter/0.1 (+https://cryptomonitor.info)"
