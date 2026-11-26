import logging
from datetime import datetime, timezone
from typing import Any, Dict, Optional
from uuid import uuid4
from config.database import is_mongo_available, user_collection
import pymongo.errors

logger = logging.getLogger(__name__)


class UserRepository:

    def __init__(self, collection=None):
        self.collection = (
            collection if collection is not None else user_collection
        )
        self._memory_users: dict[str, dict[str, Any]] = {}

    def create(self, user_dict: Dict[str, Any]) -> Dict[str, Any]:
        if "user_id" not in user_dict:
            user_dict["user_id"] = str(uuid4())
        if "created_at" not in user_dict:
            user_dict["created_at"] = datetime.now(timezone.utc)

        if is_mongo_available():
            try:
                self.collection.insert_one(user_dict)
                return user_dict
            except pymongo.errors.PyMongoError as e:
                logger.warning(f"MongoDB unavailable ({e}), using in-memory store.")

        self._memory_users[user_dict["user_id"]] = dict(user_dict)
        return user_dict

    def find_by_email(self, email: str) -> Optional[Dict[str, Any]]:
        if is_mongo_available():
            try:
                user = self.collection.find_one({"email": email})
                if user:
                    return user
            except pymongo.errors.PyMongoError as e:
                logger.warning(f"MongoDB unavailable ({e}), querying in-memory store.")

        for user in self._memory_users.values():
            if user.get("email") == email:
                return user
        return None

    def find_by_id(self, user_id: str) -> Optional[Dict[str, Any]]:
        if is_mongo_available():
            try:
                user = self.collection.find_one({"user_id": user_id})
                if user:
                    return user
            except pymongo.errors.PyMongoError as e:
                logger.warning(f"MongoDB unavailable ({e}), querying in-memory store.")

        return self._memory_users.get(user_id)

    def update_access_token(self, user_id: str, access_token: str) -> bool:
        updated = False
        if is_mongo_available():
            try:
                result = self.collection.update_one(
                    {"user_id": user_id}, {"$set": {"access_token": access_token}}
                )
                updated = result.modified_count > 0
            except pymongo.errors.PyMongoError as e:
                logger.warning(f"MongoDB unavailable ({e}), updating in-memory store.")

        if user_id in self._memory_users:
            self._memory_users[user_id]["access_token"] = access_token
            updated = True
        return updated

    def update_password(self, user_id: str, new_hash_password: str) -> bool:
        updated = False
        if is_mongo_available():
            try:
                result = self.collection.update_one(
                    {"user_id": user_id},
                    {
                        "$set": {
                            "hash_password": new_hash_password,
                            "updated_at": datetime.now(timezone.utc),
                        }
                    },
                )
                updated = result.modified_count > 0
            except pymongo.errors.PyMongoError as e:
                logger.warning(f"MongoDB unavailable ({e}), updating in-memory store.")

        if user_id in self._memory_users:
            self._memory_users[user_id]["hash_password"] = new_hash_password
            self._memory_users[user_id]["updated_at"] = datetime.now(timezone.utc)
            updated = True
        return updated


user_repository = UserRepository()
