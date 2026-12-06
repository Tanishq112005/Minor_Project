import logging
import os
import time
from typing import Callable, Optional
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

_client: Optional[MongoClient] = None
_db = None
_user_collection = None
_chat_collection = None

_mongo_available = None
_last_mongo_check = 0.0
_MONGO_RETRY_COOLDOWN_SECONDS = 15.0


def get_client() -> MongoClient:
    """Lazily initialize MongoClient so module imports never block on SRV DNS."""
    global _client
    if _client is None:
        mongo_kwargs = {"serverSelectionTimeoutMS": 2500}
        if MONGODB_URL.startswith("mongodb+srv://") or "tls=true" in MONGODB_URL.lower():
            try:
                import certifi

                mongo_kwargs["tlsCAFile"] = certifi.where()
            except ImportError:
                pass
        _client = MongoClient(MONGODB_URL, **mongo_kwargs)
    return _client


def get_db():
    global _db
    if _db is None:
        _db = get_client()[MONGODB_DB_NAME]
    return _db


def get_user_collection():
    global _user_collection
    if _user_collection is None:
        _user_collection = get_db()["user"]
    return _user_collection


def get_chat_collection():
    global _chat_collection
    if _chat_collection is None:
        _chat_collection = get_db()["chat"]
    return _chat_collection


class _LazyProxy:
    """Defer MongoDB client/collection resolution until first attribute or item access."""

    def __init__(self, getter: Callable):
        self._getter = getter

    def __getattr__(self, name: str):
        return getattr(self._getter(), name)

    def __getitem__(self, key):
        return self._getter()[key]

    def __bool__(self) -> bool:
        return True


client = _LazyProxy(get_client)
db = _LazyProxy(get_db)
user_collection = _LazyProxy(get_user_collection)
chat_collection = _LazyProxy(get_chat_collection)


def is_mongo_available() -> bool:
    global _mongo_available, _last_mongo_check
    if _mongo_available is True:
        return True
    now = time.time()
    if _mongo_available is False and (now - _last_mongo_check) < _MONGO_RETRY_COOLDOWN_SECONDS:
        return False
    _last_mongo_check = now
    try:
        get_client().admin.command("ping")
        _mongo_available = True
    except pymongo.errors.PyMongoError as e:
        _mongo_available = False
        logger.warning(
            f"MongoDB server not reachable ({e}). Operations will use in-memory store for development."
        )
    return _mongo_available
