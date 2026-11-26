from datetime import datetime, timezone
from typing import List
from uuid import uuid4
from pydantic import BaseModel, Field


class ChatMessage(BaseModel):
    human_message: str
    ai_response: str
    time_asked: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )


class ChatSession(BaseModel):
    chat_session_id: str = Field(default_factory=lambda: str(uuid4()))
    messages: List[ChatMessage] = Field(default_factory=list)


class UserChat(BaseModel):
    user_id: str
    sessions: List[ChatSession] = Field(default_factory=list)


class ChatSessionDocument(BaseModel):
    user_id: str
    chat_session_id: str = Field(default_factory=lambda: str(uuid4()))
    messages: List[ChatMessage] = Field(default_factory=list)
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
