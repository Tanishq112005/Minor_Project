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

    def get_particular_chat(
        self, chat_session_id: str, user_id: str
    ) -> ChatSessionResponse:
        chat = self.repo.get_chat_by_id(chat_session_id, user_id=user_id)
        if not chat:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Chat session '{chat_session_id}' not found",
            )
        return ChatSessionResponse(**chat)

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
