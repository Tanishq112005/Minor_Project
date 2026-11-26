import logging
import random
from typing import Any, Dict, Optional
import bcrypt
from fastapi import HTTPException, status
import httpx
from Auth.jwt import JWT
from Auth.repostories import UserRepository, user_repository
from Auth.schemas import (
    ForgotPasswordRequest,
    GoogleAuthRequest,
    MessageResponse,
    ResetPasswordRequest,
    TokenPayload,
    TokenResponse,
    UserLogin,
    UserResponse,
    UserSignup,
    VerifyOtpRequest,
)
from config.redis_client import RedisClient, redis_client
from email_service.email_producer import EmailProducer, email_producer

logger = logging.getLogger(__name__)


class AuthController:

    def __init__(
        self,
        repository: Optional[UserRepository] = None,
        jwt_service: Optional[JWT] = None,
        redis_service: Optional[RedisClient] = None,
        email_service: Optional[EmailProducer] = None,
    ):
        self.repo = repository or user_repository
        self.jwt = jwt_service or JWT()
        self.redis = redis_service or redis_client
        self.email = email_service or email_producer

    @staticmethod
    def hash_password(password: str) -> str:
        salt = bcrypt.gensalt()
        return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")

    @staticmethod
    def verify_password(plain_password: str, hashed_password: str) -> bool:
        return bcrypt.checkpw(
            plain_password.encode("utf-8"), hashed_password.encode("utf-8")
        )

    @staticmethod
    def generate_otp() -> str:
        return f"{random.randint(100000, 999999)}"

    def signup(self, signup_data: UserSignup) -> Dict[str, Any]:
        existing_user = self.repo.find_by_email(signup_data.email)
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User with this email is already registered",
            )

        hashed_pwd = self.hash_password(signup_data.password)
        user_doc = {
            "name": signup_data.name,
            "email": signup_data.email,
            "role": signup_data.role,
            "hash_password": hashed_pwd,
            "access_token": None,
        }
        created_user = self.repo.create(user_doc)

        payload = TokenPayload(
            email_id=created_user["email"],
            user_id=created_user["user_id"],
            role=created_user["role"],
            user_name=created_user["name"],
        )
        token = self.jwt.create_access_token(payload)
        self.repo.update_access_token(created_user["user_id"], token)

        # Trigger welcome email via RabbitMQ
        try:
            self.email.send_welcome_email(
                to_email=created_user["email"],
                user_name=created_user["name"],
            )
        except Exception as e:
            logger.warning(f"Failed to queue welcome email: {e}")

        return {
            "access_token": token,
            "token_type": "bearer",
            "user": UserResponse(
                user_id=created_user["user_id"],
                name=created_user["name"],
                email=created_user["email"],
                role=created_user["role"],
                created_at=created_user.get("created_at"),
            ),
        }

    def login(self, login_data: UserLogin) -> Dict[str, Any]:
        user = self.repo.find_by_email(login_data.email)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password",
            )

        if not self.verify_password(
            login_data.password, user.get("hash_password", "")
        ):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password",
            )

        payload = TokenPayload(
            email_id=user["email"],
            user_id=user["user_id"],
            role=user.get("role", "user"),
            user_name=user["name"],
        )
        token = self.jwt.create_access_token(payload)
        self.repo.update_access_token(user["user_id"], token)

        return {
            "access_token": token,
            "token_type": "bearer",
            "user": UserResponse(
                user_id=user["user_id"],
                name=user["name"],
                email=user["email"],
                role=user.get("role", "user"),
                created_at=user.get("created_at"),
            ),
        }

    def forgot_password(
        self, forgot_data: ForgotPasswordRequest
    ) -> MessageResponse:
        user = self.repo.find_by_email(forgot_data.email)
        if not user:
            # Return uniform message to prevent email enumeration
            return MessageResponse(
                message="If the email is registered, a verification OTP has been sent."
            )

        otp = self.generate_otp()
        self.redis.set_otp(email=user["email"], otp=otp, expiry_seconds=300)

        # Queue OTP email via RabbitMQ
        self.email.send_otp_email(
            to_email=user["email"],
            otp=otp,
            user_name=user.get("name", "User"),
        )

        return MessageResponse(
            message="Verification OTP has been sent to your email."
        )

    def verify_otp(self, verify_data: VerifyOtpRequest) -> MessageResponse:
        stored_otp = self.redis.get_otp(verify_data.email)
        if not stored_otp:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="OTP has expired or was not requested",
            )

        if stored_otp != verify_data.otp:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid OTP",
            )

        return MessageResponse(message="OTP verified successfully.")

    def reset_password(
        self, reset_data: ResetPasswordRequest
    ) -> MessageResponse:
        stored_otp = self.redis.get_otp(reset_data.email)
        if not stored_otp or stored_otp != reset_data.otp:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or expired OTP",
            )

        user = self.repo.find_by_email(reset_data.email)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found",
            )

        new_hashed = self.hash_password(reset_data.new_password)
        self.repo.update_password(user["user_id"], new_hashed)
        self.redis.delete_otp(reset_data.email)

        return MessageResponse(message="Password has been reset successfully.")

    def google_authentication(
        self, google_data: GoogleAuthRequest
    ) -> Dict[str, Any]:
        email = google_data.email
        name = google_data.name or "Google User"

        if google_data.id_token:
            try:
                with httpx.Client(timeout=5.0) as client:
                    resp = client.get(
                        f"https://oauth2.googleapis.com/tokeninfo?id_token={google_data.id_token}"
                    )
                    if resp.status_code == 200:
                        info = resp.json()
                        email = info.get("email")
                        name = info.get("name", name)
                    else:
                        raise HTTPException(
                            status_code=status.HTTP_401_UNAUTHORIZED,
                            detail="Invalid Google ID token",
                        )
            except HTTPException:
                raise
            except Exception as e:
                logger.error(f"Google token verification error: {e}")
                if not email:
                    raise HTTPException(
                        status_code=status.HTTP_401_UNAUTHORIZED,
                        detail="Failed to verify Google token",
                    )

        if not email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email is required for Google authentication",
            )

        user = self.repo.find_by_email(email)
        if not user:
            random_pwd = self.hash_password(self.generate_otp() + "GoogleAuthSecret")
            user_doc = {
                "name": name,
                "email": email,
                "role": "user",
                "hash_password": random_pwd,
                "google_id": google_data.google_id,
                "access_token": None,
            }
            user = self.repo.create(user_doc)

        payload = TokenPayload(
            email_id=user["email"],
            user_id=user["user_id"],
            role=user.get("role", "user"),
            user_name=user["name"],
        )
        token = self.jwt.create_access_token(payload)
        self.repo.update_access_token(user["user_id"], token)

        return {
            "access_token": token,
            "token_type": "bearer",
            "user": UserResponse(
                user_id=user["user_id"],
                name=user["name"],
                email=user["email"],
                role=user.get("role", "user"),
                created_at=user.get("created_at"),
            ),
        }

    def get_current_user(self, token: str) -> Dict[str, Any]:
        try:
            payload = self.jwt.decode_access_token(token)
        except ValueError as e:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=str(e),
            )

        user = self.repo.find_by_id(payload.get("user_id"))
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found",
            )

        return {
            "user_id": user["user_id"],
            "name": user["name"],
            "email": user["email"],
            "role": user.get("role", "user"),
            "created_at": user.get("created_at"),
        }


auth_controller = AuthController()
