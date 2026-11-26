from datetime import datetime, timezone
from typing import List, Optional
from uuid import uuid4
from pydantic import BaseModel, Field


class ChatMessage(BaseModel):
    human_message: str
    ai_response: str
    time_asked: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )


class CreateChatRequest(BaseModel):
    title: Optional[str] = "New Chat"
    initial_message: Optional[str] = None


class CreateMessageRequest(BaseModel):
    human_message: str
    ai_response: Optional[str] = None


class UpdateChatTitleRequest(BaseModel):
    title: str


class ChatSessionResponse(BaseModel):
    chat_session_id: str
    user_id: str
    title: str
    messages: List[ChatMessage] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


class ChatSessionSummary(BaseModel):
    chat_session_id: str
    user_id: str
    title: str
    message_count: int
    created_at: datetime
    updated_at: datetime


class MessageResponse(BaseModel):
    message: str
    status: str = "success"
