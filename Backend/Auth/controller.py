import logging
import random
from typing import Any, Dict, Optional
import bcrypt
from fastapi import HTTPException, status
import httpx
from Auth.jwt import JWT
from Auth.repostories import UserRepository, user_repository
from Auth.schemas import (
    ChangePasswordRequest,
    ForgotPasswordRequest,
    GoogleAuthRequest,
    MessageResponse,
    RefreshTokenRequest,
    ResetPasswordRequest,
    SendOtpRequest,
    TokenPayload,
    TokenResponse,
    UserLogin,
    UserResponse,
    UserSignup,
    VerifyOtpRequest,
    VerifyPasswordRequest,
    VerifyPasswordResponse,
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
    def verify_password_hash(plain_password: str, hashed_password: str) -> bool:
        return bcrypt.checkpw(
            plain_password.encode("utf-8"), hashed_password.encode("utf-8")
        )

    @staticmethod
    def generate_otp() -> str:
        return f"{random.randint(100000, 999999)}"

    def signup(self, signup_data: UserSignup) -> Dict[str, Any]:
        normalized_email = signup_data.email.strip().lower()
        existing_user = self.repo.find_by_email(normalized_email)
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User with this email is already registered",
            )

        hashed_pwd = self.hash_password(signup_data.password)
        user_doc = {
            "name": signup_data.name,
            "email": normalized_email,
            "role": signup_data.role,
            "hash_password": hashed_pwd,
            "access_token": None,
            "refresh_token": None,
        }
        created_user = self.repo.create(user_doc)

        payload = TokenPayload(
            email_id=created_user["email"],
            user_id=created_user["user_id"],
            role=created_user["role"],
            user_name=created_user["name"],
        )
        access_token = self.jwt.create_access_token(payload)
        refresh_token = self.jwt.create_refresh_token(payload)
        self.repo.update_tokens(
            created_user["user_id"],
            access_token=access_token,
            refresh_token=refresh_token,
        )

        try:
            self.email.send_welcome_email(
                to_email=created_user["email"],
                user_name=created_user["name"],
            )
        except Exception as e:
            logger.warning(f"Failed to queue welcome email: {e}")

        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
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

        if not self.verify_password_hash(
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
        access_token = self.jwt.create_access_token(payload)
        refresh_token = self.jwt.create_refresh_token(payload)
        self.repo.update_tokens(
            user["user_id"],
            access_token=access_token,
            refresh_token=refresh_token,
        )

        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
            "user": UserResponse(
                user_id=user["user_id"],
                name=user["name"],
                email=user["email"],
                role=user.get("role", "user"),
                created_at=user.get("created_at"),
            ),
        }

    def refresh_access_token(
        self, refresh_in: RefreshTokenRequest
    ) -> TokenResponse:
        try:
            payload = self.jwt.decode_refresh_token(refresh_in.refresh_token)
        except ValueError as e:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=str(e),
            )

        user_id = payload.get("user_id")
        user = self.repo.find_by_id(user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found",
            )

        new_payload = TokenPayload(
            email_id=user["email"],
            user_id=user["user_id"],
            role=user.get("role", "user"),
            user_name=user["name"],
        )
        new_access_token = self.jwt.create_access_token(new_payload)
        new_refresh_token = self.jwt.create_refresh_token(new_payload)
        self.repo.update_tokens(
            user["user_id"],
            access_token=new_access_token,
            refresh_token=new_refresh_token,
        )

        return TokenResponse(
            access_token=new_access_token,
            refresh_token=new_refresh_token,
            token_type="bearer",
        )

    def send_otp(self, otp_in: SendOtpRequest) -> MessageResponse:
        normalized_email = otp_in.email.strip().lower()
        user = self.repo.find_by_email(normalized_email)
        user_name = user.get("name", "User") if user else "User"

        otp = self.generate_otp()
        self.redis.set_otp(email=normalized_email, otp=otp, expiry_seconds=300)

        # Publish email task to RabbitMQ
        self.email.send_otp_email(
            to_email=normalized_email,
            otp=otp,
            user_name=user_name,
        )

        return MessageResponse(
            message=f"Verification OTP sent to {normalized_email} successfully."
        )

    def verify_password(
        self, verify_in: VerifyPasswordRequest
    ) -> VerifyPasswordResponse:
        user = self.repo.find_by_email(verify_in.email)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found",
            )

        if not self.verify_password_hash(
            verify_in.password, user.get("hash_password", "")
        ):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid password",
            )

        return VerifyPasswordResponse(
            valid=True,
            message="Password verified successfully",
            user_id=user["user_id"],
        )

    def change_password(
        self, user_id: str, change_in: ChangePasswordRequest
    ) -> MessageResponse:
        user = self.repo.find_by_id(user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found",
            )

        if not self.verify_password_hash(
            change_in.old_password, user.get("hash_password", "")
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Incorrect current password",
            )

        new_hashed = self.hash_password(change_in.new_password)
        self.repo.update_password(user_id, new_hashed)
        return MessageResponse(message="Password changed successfully.")

    def logout(self, user_id: str) -> MessageResponse:
        self.repo.clear_tokens(user_id)
        return MessageResponse(message="Logged out successfully.")

    def forgot_password(
        self, forgot_data: ForgotPasswordRequest
    ) -> MessageResponse:
        return self.send_otp(SendOtpRequest(email=forgot_data.email, purpose="password_reset"))

    def verify_otp(self, verify_data: VerifyOtpRequest) -> MessageResponse:
        normalized_email = verify_data.email.strip().lower()
        stored_otp = self.redis.get_otp(normalized_email)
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
        normalized_email = reset_data.email.strip().lower()
        stored_otp = self.redis.get_otp(normalized_email)
        if not stored_otp or stored_otp != reset_data.otp:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or expired OTP",
            )

        user = self.repo.find_by_email(normalized_email)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found",
            )

        new_hashed = self.hash_password(reset_data.new_password)
        self.repo.update_password(user["user_id"], new_hashed)
        self.redis.delete_otp(normalized_email)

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
                "refresh_token": None,
            }
            user = self.repo.create(user_doc)

        payload = TokenPayload(
            email_id=user["email"],
            user_id=user["user_id"],
            role=user.get("role", "user"),
            user_name=user["name"],
        )
        access_token = self.jwt.create_access_token(payload)
        refresh_token = self.jwt.create_refresh_token(payload)
        self.repo.update_tokens(
            user["user_id"],
            access_token=access_token,
            refresh_token=refresh_token,
        )

        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
            "user": UserResponse(
                user_id=user["user_id"],
                name=user["name"],
                email=user["email"],
                role=user.get("role", "user"),
                created_at=user.get("created_at"),
            ),
        }

    def get_current_user(self, user_or_token: Any) -> Dict[str, Any]:
        if isinstance(user_or_token, dict) and "user_id" in user_or_token:
            user_id = user_or_token["user_id"]
        elif isinstance(user_or_token, str) and "." in user_or_token:
            try:
                payload = self.jwt.decode_access_token(user_or_token)
                user_id = payload.get("user_id")
            except ValueError as e:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail=str(e),
                )
        elif isinstance(user_or_token, str):
            user_id = user_or_token
        else:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid user identifier",
            )

        user = self.repo.find_by_id(user_id)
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
