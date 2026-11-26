from datetime import datetime, timezone
import logging
from typing import Any, Dict, List, Optional
from fastapi import HTTPException, status
from Chat.repostories import ChatRepository, chat_repository
from Chat.schemas import (
    ChatMessage,
    ChatSessionResponse,
    ChatSessionSummary,
    CreateChatRequest,
    CreateMessageRequest,
    MessageResponse,
    UpdateChatTitleRequest,
)

logger = logging.getLogger(__name__)


class ChatController:

    def __init__(self, repository: Optional[ChatRepository] = None):
        self.repo = repository or chat_repository

    def create_new_chat(
        self, user_id: str, chat_in: CreateChatRequest
    ) -> ChatSessionResponse:
        initial_messages = []
        if chat_in.initial_message:
            initial_messages.append(
                {
                    "human_message": chat_in.initial_message,
                    "ai_response": "I am here to help you. How can I assist you today?",
                    "time_asked": datetime.now(timezone.utc),
                }
            )

        chat_doc = self.repo.create_chat(
            user_id=user_id,
            title=chat_in.title or "New Chat",
            initial_messages=initial_messages,
        )
        return ChatSessionResponse(**chat_doc)

    def get_all_user_chats(self, user_id: str) -> List[ChatSessionSummary]:
        try:
            from Chat.chat_consumer import chat_consumer
            chat_consumer.drain_fallback_queue()
        except Exception:
            pass

        chats = self.repo.get_user_chats(user_id)
        summaries = []
        for c in chats:
            summaries.append(
                ChatSessionSummary(
                    chat_session_id=c["chat_session_id"],
                    user_id=c["user_id"],
                    title=c.get("title", "Chat"),
                    message_count=len(c.get("messages", [])),
                    created_at=c["created_at"],
                    updated_at=c["updated_at"],
                )
            )
        return summaries

    def reload_and_sync_chat(
        self, chat_session_id: str, user_id: str
    ) -> ChatSessionResponse:
        """Simultaneously query MongoDB and Redis checkpointer, merge messages

        from both sources, reconcile any divergence, and return the complete,
        unified chat session so the user never misses out on recent turns.
        """
        # 1. Drain any pending messages from in-memory fallback / queue
        try:
            from Chat.chat_consumer import chat_consumer
            chat_consumer.drain_fallback_queue()
        except Exception as e:
            logger.debug(f"Queue drain during reload: {e}")

        # 2. Check MongoDB database for the chat session
        mongo_chat = self.repo.get_chat_by_id(chat_session_id, user_id=user_id)
        mongo_messages = mongo_chat.get("messages", []) if mongo_chat else []

        # 3. Check Redis checkpointer for the thread
        redis_messages: List[Dict[str, Any]] = []
        try:
            from AI.checkpointer import checkpointer
            redis_messages = checkpointer.get_thread_checkpoint_messages(
                chat_session_id
            )
        except Exception as e:
            logger.warning(
                f"Redis checkpointer inspection during reload failed: {e}"
            )

        # 4. If neither MongoDB nor Redis knows about this session, 404
        if not mongo_chat and not redis_messages:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Chat session '{chat_session_id}' not found in MongoDB or Redis",
            )

        # 5. Merge and deduplicate messages from both stores
        seen_keys = set()
        unified_messages: List[Dict[str, Any]] = []

        for m in mongo_messages:
            h = m.get("human_message", "").strip()
            a = m.get("ai_response", "").strip()
            key = (h, a)
            if key not in seen_keys:
                seen_keys.add(key)
                unified_messages.append(m)

        for m in redis_messages:
            h = m.get("human_message", "").strip()
            a = m.get("ai_response", "").strip()
            key = (h, a)
            if key not in seen_keys:
                seen_keys.add(key)
                unified_messages.append(m)

        # 6. Reconcile MongoDB: persist merged messages
        synchronized_doc = self.repo.sync_messages(
            chat_session_id=chat_session_id,
            user_id=user_id,
            messages=unified_messages,
            title=mongo_chat.get("title") if mongo_chat else None,
        )

        # 7. Reconcile Redis: ensure Redis checkpointer also has full unified history
        try:
            from AI.checkpointer import checkpointer
            checkpointer.sync_thread_messages(
                thread_id=chat_session_id,
                user_name=user_id,
                messages=unified_messages,
            )
        except Exception as e:
            logger.debug(f"Redis state synchronization failed: {e}")

        return ChatSessionResponse(**synchronized_doc)

    def get_particular_chat(
        self, chat_session_id: str, user_id: str
    ) -> ChatSessionResponse:
        return self.reload_and_sync_chat(chat_session_id, user_id)

    def create_new_message(
        self,
        chat_session_id: str,
        user_id: str,
        msg_in: CreateMessageRequest,
    ) -> ChatSessionResponse:
        chat = self.repo.get_chat_by_id(chat_session_id, user_id=user_id)
        if not chat:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Chat session '{chat_session_id}' not found",
            )

        # Generate standard AI response placeholder if none provided
        ai_resp = (
            msg_in.ai_response
            if msg_in.ai_response is not None
            else f"Response received for: {msg_in.human_message}"
        )

        message_dict = {
            "human_message": msg_in.human_message,
            "ai_response": ai_resp,
            "time_asked": datetime.now(timezone.utc),
        }

        updated_chat = self.repo.add_message(
            chat_session_id, user_id, message_dict
        )
        if not updated_chat:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to record message in chat session",
            )

        return ChatSessionResponse(**updated_chat)

    def update_chat_title(
        self,
        chat_session_id: str,
        user_id: str,
        title_in: UpdateChatTitleRequest,
    ) -> MessageResponse:
        success = self.repo.update_chat_title(
            chat_session_id, user_id, title_in.title
        )
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Chat session '{chat_session_id}' not found",
            )
        return MessageResponse(
            message=f"Chat title updated to '{title_in.title}'"
        )

    def delete_chat(
        self, chat_session_id: str, user_id: str
    ) -> MessageResponse:
        success = self.repo.delete_chat(chat_session_id, user_id)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Chat session '{chat_session_id}' not found",
            )
        return MessageResponse(
            message=f"Chat session '{chat_session_id}' deleted successfully."
        )

    def delete_all_user_chats(self, user_id: str) -> MessageResponse:
        count = self.repo.delete_all_user_chats(user_id)
        return MessageResponse(
            message=f"Deleted {count} chat sessions successfully."
        )


chat_controller = ChatController()
