from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr


class TokenPayload(BaseModel):
    email_id: str
    user_id: str
    role: str
    user_name: str
    exp: Optional[int] = None
    iat: Optional[int] = None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserSignup(BaseModel):
    name: str
    email: EmailStr
    password: str
    role: str = "user"


UserRegister = UserSignup


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class VerifyOtpRequest(BaseModel):
    email: EmailStr
    otp: str


class ResetPasswordRequest(BaseModel):
    email: EmailStr
    otp: str
    new_password: str


class GoogleAuthRequest(BaseModel):
    id_token: Optional[str] = None
    email: Optional[EmailStr] = None
    name: Optional[str] = None
    google_id: Optional[str] = None


class UserResponse(BaseModel):
    user_id: str
    name: str
    email: str
    role: str
    created_at: Optional[datetime] = None


class MessageResponse(BaseModel):
    message: str
    status: str = "success"
