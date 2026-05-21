import os
import logging
from pathlib import Path
import psycopg2
from psycopg2.extras import RealDictCursor, register_uuid  # 1. Import register_uuid
from contextlib import contextmanager
from dotenv import load_dotenv
try:
    from Project.logger import get_logger
except ModuleNotFoundError:
    from logger import get_logger
# 2. Register UUID adapter globally for psycopg2
register_uuid()

logger = get_logger(__name__)

_ROOT = Path(__file__).resolve().parents[1]

def load_env_file():
    path = _ROOT / ".env"
    if path.is_file():
        load_dotenv(path)
    else:
        logger.warning("No .env file found at %s", path)

def _require(name: str) -> str:
    val = os.environ.get(name)
    if not val:
        raise ValueError(f"Missing environment variable: {name}")
    return val.strip()

@contextmanager
def get_connection():
    load_env_file()
    conn = None
    try:
        conn = psycopg2.connect(
            host=_require("POSTGRES_HOST"),
            port=_require("POSTGRES_PORT"),
            dbname=_require("POSTGRES_DB"),
            user=_require("POSTGRES_USER"),
            password=_require("POSTGRES_PASSWORD"),
            sslmode="require",
            cursor_factory=RealDictCursor
        )
        yield conn
    except Exception as e:
        logger.error("Database connection error: %s", str(e))
        raise e
    finally:
        if conn:
            conn.close()
