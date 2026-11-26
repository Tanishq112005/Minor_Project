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
    token_type: Optional[str] = "access"


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: Optional[str] = None
    token_type: str = "bearer"


class RefreshTokenRequest(BaseModel):
    refresh_token: str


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


class SendOtpRequest(BaseModel):
    email: EmailStr
    purpose: Optional[str] = "verification"


class VerifyOtpRequest(BaseModel):
    email: EmailStr
    otp: str


class ResetPasswordRequest(BaseModel):
    email: EmailStr
    otp: str
    new_password: str


class VerifyPasswordRequest(BaseModel):
    email: EmailStr
    password: str


class VerifyPasswordResponse(BaseModel):
    valid: bool
    message: str
    user_id: Optional[str] = None


class ChangePasswordRequest(BaseModel):
    old_password: str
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
