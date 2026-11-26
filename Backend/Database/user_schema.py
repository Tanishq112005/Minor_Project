from datetime import datetime, timezone
from typing import Optional
from uuid import uuid4
from pydantic import BaseModel, EmailStr, Field


class UserSchema(BaseModel):
    user_id: str = Field(default_factory=lambda: str(uuid4()))
    name: str
    email: EmailStr
    role: str = "user"
    hash_password: str
    access_token: Optional[str] = None
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
