import logging
import os
import time
from dotenv import load_dotenv
from pymongo import MongoClient
import pymongo.errors

load_dotenv()
_backend_env = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".env"))
if os.path.exists(_backend_env):
    load_dotenv(_backend_env, override=False)

logger = logging.getLogger(__name__)

MONGODB_URL = os.getenv("MONGODB_URL", "mongodb://localhost:27017")
MONGODB_DB_NAME = os.getenv("MONGODB_DB_NAME", "minor_project_db")

_mongo_kwargs = {"serverSelectionTimeoutMS": 2500}
if MONGODB_URL.startswith("mongodb+srv://") or "tls=true" in MONGODB_URL.lower():
    try:
        import certifi
        _mongo_kwargs["tlsCAFile"] = certifi.where()
    except ImportError:
        pass

client = MongoClient(MONGODB_URL, **_mongo_kwargs)
db = client[MONGODB_DB_NAME]

user_collection = db["user"]
chat_collection = db["chat"]

_mongo_available = None
_last_mongo_check = 0.0
_MONGO_RETRY_COOLDOWN_SECONDS = 15.0


def is_mongo_available() -> bool:
    global _mongo_available, _last_mongo_check
    if _mongo_available is True:
        return True
    now = time.time()
    if _mongo_available is False and (now - _last_mongo_check) < _MONGO_RETRY_COOLDOWN_SECONDS:
        return False
    _last_mongo_check = now
    try:
        client.admin.command("ping")
        _mongo_available = True
    except pymongo.errors.PyMongoError as e:
        _mongo_available = False
        logger.warning(
            f"MongoDB server not reachable ({e}). Operations will use in-memory store for development."
        )
    return _mongo_available


def get_db():
    return db


def get_user_collection():
    return user_collection


def get_chat_collection():
    return chat_collection

