import logging
import os
from dotenv import load_dotenv
from pymongo import MongoClient
import pymongo.errors

load_dotenv()
logger = logging.getLogger(__name__)

MONGODB_URL = os.getenv("MONGODB_URL", "mongodb://localhost:27017")
MONGODB_DB_NAME = os.getenv("MONGODB_DB_NAME", "minor_project_db")

client = MongoClient(MONGODB_URL, serverSelectionTimeoutMS=500)
db = client[MONGODB_DB_NAME]

user_collection = db["user"]
chat_collection = db["chat"]

_mongo_available = None


def is_mongo_available() -> bool:
    global _mongo_available
    if _mongo_available is not None:
        return _mongo_available
    try:
        client.admin.command("ping")
        _mongo_available = True
    except pymongo.errors.PyMongoError:
        _mongo_available = False
        logger.warning(
            "MongoDB server not reachable. Operations will use in-memory store for development."
        )
    return _mongo_available


def get_db():
    return db


def get_user_collection():
    return user_collection


def get_chat_collection():
    return chat_collection

