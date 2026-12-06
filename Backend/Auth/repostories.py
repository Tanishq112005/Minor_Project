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
        normalized = email.strip().lower()
        if is_mongo_available():
            try:
                user = self.collection.find_one({"email": normalized})
                if not user and normalized != email:
                    user = self.collection.find_one({"email": email})
                if user:
                    return user
            except pymongo.errors.PyMongoError as e:
                logger.warning(f"MongoDB unavailable ({e}), querying in-memory store.")

        for user in self._memory_users.values():
            stored_email = (user.get("email") or "").strip().lower()
            if stored_email == normalized:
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
        return self.update_tokens(user_id, access_token=access_token)

    def update_refresh_token(self, user_id: str, refresh_token: str) -> bool:
        return self.update_tokens(user_id, refresh_token=refresh_token)

    def update_tokens(
        self,
        user_id: str,
        access_token: Optional[str] = None,
        refresh_token: Optional[str] = None,
    ) -> bool:
        updated = False
        update_fields: Dict[str, Any] = {"updated_at": datetime.now(timezone.utc)}
        if access_token is not None:
            update_fields["access_token"] = access_token
        if refresh_token is not None:
            update_fields["refresh_token"] = refresh_token

        if is_mongo_available():
            try:
                result = self.collection.update_one(
                    {"user_id": user_id}, {"$set": update_fields}
                )
                updated = result.modified_count > 0
            except pymongo.errors.PyMongoError as e:
                logger.warning(f"MongoDB unavailable ({e}), updating in-memory store.")

        if user_id in self._memory_users:
            self._memory_users[user_id].update(update_fields)
            updated = True
        return updated

    def clear_tokens(self, user_id: str) -> bool:
        return self.update_tokens(user_id, access_token="", refresh_token="")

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

    def delete_user(self, user_id: str) -> bool:
        deleted = False
        if is_mongo_available():
            try:
                result = self.collection.delete_one({"user_id": user_id})
                deleted = result.deleted_count > 0
            except pymongo.errors.PyMongoError as e:
                logger.warning(f"MongoDB unavailable ({e}), deleting in-memory store.")

        if user_id in self._memory_users:
            del self._memory_users[user_id]
            deleted = True
        return deleted


user_repository = UserRepository()
