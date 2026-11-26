import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from uuid import uuid4
from config.database import chat_collection, is_mongo_available
import pymongo.errors

logger = logging.getLogger(__name__)


class ChatRepository:

    def __init__(self, collection=None):
        self.collection = (
            collection if collection is not None else chat_collection
        )
        self._memory_chats: Dict[str, Dict[str, Any]] = {}

    def create_chat(
        self,
        user_id: str,
        title: str = "New Chat",
        initial_messages: Optional[List[Dict[str, Any]]] = None,
        chat_session_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        now = datetime.now(timezone.utc)
        session_id = chat_session_id or str(uuid4())
        chat_doc = {
            "chat_session_id": session_id,
            "user_id": user_id,
            "title": title,
            "messages": initial_messages or [],
            "created_at": now,
            "updated_at": now,
        }

        if is_mongo_available():
            try:
                self.collection.insert_one(chat_doc)
                doc_copy = dict(chat_doc)
                doc_copy.pop("_id", None)
                return doc_copy
            except pymongo.errors.PyMongoError as e:
                logger.warning(
                    f"MongoDB chat insert failed ({e}), using memory fallback."
                )

        self._memory_chats[session_id] = dict(chat_doc)
        return dict(chat_doc)

    def get_user_chats(self, user_id: str) -> List[Dict[str, Any]]:
        results: List[Dict[str, Any]] = []

        if is_mongo_available():
            try:
                cursor = self.collection.find(
                    {"user_id": user_id}, {"_id": 0}
                ).sort("updated_at", -1)
                results = list(cursor)
                if results:
                    return results
            except pymongo.errors.PyMongoError as e:
                logger.warning(
                    f"MongoDB get_user_chats failed ({e}), using memory fallback."
                )

        for chat in self._memory_chats.values():
            if chat.get("user_id") == user_id:
                results.append(dict(chat))

        results.sort(
            key=lambda c: c.get("updated_at", datetime.min), reverse=True
        )
        return results

    def get_chat_by_id(
        self, chat_session_id: str, user_id: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        query: Dict[str, Any] = {"chat_session_id": chat_session_id}
        if user_id:
            query["user_id"] = user_id

        if is_mongo_available():
            try:
                chat = self.collection.find_one(query, {"_id": 0})
                if chat:
                    return chat
            except pymongo.errors.PyMongoError as e:
                logger.warning(
                    f"MongoDB get_chat_by_id failed ({e}), using memory fallback."
                )

        chat = self._memory_chats.get(chat_session_id)
        if chat:
            if user_id and chat.get("user_id") != user_id:
                return None
            return dict(chat)
        return None

    def add_message(
        self,
        chat_session_id: str,
        user_id: str,
        message_dict: Dict[str, Any],
    ) -> Optional[Dict[str, Any]]:
        now = datetime.now(timezone.utc)
        if "time_asked" not in message_dict:
            message_dict["time_asked"] = now

        if is_mongo_available():
            try:
                result = self.collection.update_one(
                    {"chat_session_id": chat_session_id, "user_id": user_id},
                    {
                        "$push": {"messages": message_dict},
                        "$set": {"updated_at": now},
                    },
                )
                if result.matched_count > 0:
                    return self.get_chat_by_id(chat_session_id, user_id)
            except pymongo.errors.PyMongoError as e:
                logger.warning(
                    f"MongoDB add_message failed ({e}), using memory fallback."
                )

        chat = self._memory_chats.get(chat_session_id)
        if chat and chat.get("user_id") == user_id:
            chat.setdefault("messages", []).append(dict(message_dict))
            chat["updated_at"] = now
            return dict(chat)
        return None

    def sync_messages(
        self,
        chat_session_id: str,
        user_id: str,
        messages: List[Dict[str, Any]],
        title: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Update or create a chat session ensuring all specified messages are stored

        and deduplicated, keeping MongoDB Chat collection strictly synchronized.
        """
        now = datetime.now(timezone.utc)
        existing = self.get_chat_by_id(chat_session_id, user_id=user_id)
        if not existing:
            default_title = title or "AI Chat Session"
            if messages and not title:
                first_msg = messages[0].get("human_message", "").strip()
                if first_msg:
                    default_title = (
                        first_msg[:37] + "..." if len(first_msg) > 40 else first_msg
                    )
            return self.create_chat(
                user_id=user_id,
                title=default_title,
                initial_messages=messages,
                chat_session_id=chat_session_id,
            )

        existing_msgs = existing.get("messages", [])
        seen_keys = set()
        for m in existing_msgs:
            h = m.get("human_message", "").strip()
            a = m.get("ai_response", "").strip()
            seen_keys.add((h, a))

        merged_msgs = list(existing_msgs)
        for m in messages:
            h = m.get("human_message", "").strip()
            a = m.get("ai_response", "").strip()
            if (h, a) not in seen_keys:
                seen_keys.add((h, a))
                merged_msgs.append(m)

        if is_mongo_available():
            try:
                self.collection.update_one(
                    {"chat_session_id": chat_session_id, "user_id": user_id},
                    {
                        "$set": {
                            "messages": merged_msgs,
                            "updated_at": now,
                        }
                    },
                )
                updated = self.get_chat_by_id(chat_session_id, user_id)
                if updated:
                    return updated
            except pymongo.errors.PyMongoError as e:
                logger.warning(
                    f"MongoDB sync_messages failed ({e}), using memory fallback."
                )

        chat = self._memory_chats.get(chat_session_id)
        if chat and chat.get("user_id") == user_id:
            chat["messages"] = merged_msgs
            chat["updated_at"] = now
            return dict(chat)

        return existing

    def update_chat_title(
        self, chat_session_id: str, user_id: str, title: str
    ) -> bool:
        now = datetime.now(timezone.utc)
        if is_mongo_available():
            try:
                result = self.collection.update_one(
                    {"chat_session_id": chat_session_id, "user_id": user_id},
                    {"$set": {"title": title, "updated_at": now}},
                )
                if result.matched_count > 0:
                    return True
            except pymongo.errors.PyMongoError as e:
                logger.warning(
                    f"MongoDB update_chat_title failed ({e}), using memory fallback."
                )

        chat = self._memory_chats.get(chat_session_id)
        if chat and chat.get("user_id") == user_id:
            chat["title"] = title
            chat["updated_at"] = now
            return True
        return False

    def delete_chat(self, chat_session_id: str, user_id: str) -> bool:
        if is_mongo_available():
            try:
                result = self.collection.delete_one(
                    {"chat_session_id": chat_session_id, "user_id": user_id}
                )
                if result.deleted_count > 0:
                    return True
            except pymongo.errors.PyMongoError as e:
                logger.warning(
                    f"MongoDB delete_chat failed ({e}), using memory fallback."
                )

        chat = self._memory_chats.get(chat_session_id)
        if chat and chat.get("user_id") == user_id:
            del self._memory_chats[chat_session_id]
            return True
        return False

    def delete_all_user_chats(self, user_id: str) -> int:
        count = 0
        if is_mongo_available():
            try:
                result = self.collection.delete_many({"user_id": user_id})
                count = result.deleted_count
            except pymongo.errors.PyMongoError as e:
                logger.warning(
                    f"MongoDB delete_all_user_chats failed ({e}), using memory fallback."
                )

        to_delete = [
            cid
            for cid, c in self._memory_chats.items()
            if c.get("user_id") == user_id
        ]
        for cid in to_delete:
            del self._memory_chats[cid]
        return count or len(to_delete)


chat_repository = ChatRepository()
