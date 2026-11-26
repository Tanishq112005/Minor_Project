import os
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional, Union
from dotenv import load_dotenv
import jwt
from Auth.schemas import TokenPayload

load_dotenv()


class JWT:

    def __init__(
        self,
        secret_key: Optional[str] = None,
        algorithm: Optional[str] = None,
        expire_days: int = 1,
        refresh_expire_days: int = 7,
    ):
        self.secret_key = secret_key or os.getenv(
            "SECRET_KEY", "minor_project_jwt_super_secret_key_2026_xyz"
        )
        self.algorithm = algorithm or os.getenv("JWT_ALGORITHM", "HS256")
        self.expire_days = int(
            os.getenv("ACCESS_TOKEN_EXPIRE_DAYS", str(expire_days))
        )
        self.refresh_expire_days = int(
            os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", str(refresh_expire_days))
        )

    def create_access_token(
        self,
        payload: Union[TokenPayload, Dict[str, Any]],
        expires_delta: Optional[timedelta] = None,
    ) -> str:
        if isinstance(payload, TokenPayload):
            token_data = payload.model_dump()
        else:
            token_data = dict(payload)

        required_fields = ["email_id", "user_id", "role", "user_name"]
        for field in required_fields:
            if field not in token_data:
                raise ValueError(f"Missing required payload field: {field}")

        now = datetime.now(timezone.utc)
        expire = now + (
            expires_delta if expires_delta else timedelta(days=self.expire_days)
        )

        token_data.update({
            "token_type": "access",
            "exp": int(expire.timestamp()),
            "iat": int(now.timestamp()),
        })

        return jwt.encode(token_data, self.secret_key, algorithm=self.algorithm)

    def create_refresh_token(
        self,
        payload: Union[TokenPayload, Dict[str, Any]],
        expires_delta: Optional[timedelta] = None,
    ) -> str:
        if isinstance(payload, TokenPayload):
            token_data = payload.model_dump()
        else:
            token_data = dict(payload)

        required_fields = ["email_id", "user_id", "role", "user_name"]
        for field in required_fields:
            if field not in token_data:
                raise ValueError(f"Missing required payload field: {field}")

        now = datetime.now(timezone.utc)
        expire = now + (
            expires_delta
            if expires_delta
            else timedelta(days=self.refresh_expire_days)
        )

        token_data.update({
            "token_type": "refresh",
            "exp": int(expire.timestamp()),
            "iat": int(now.timestamp()),
        })

        return jwt.encode(token_data, self.secret_key, algorithm=self.algorithm)

    def make_access_token(
        self,
        email_id: str,
        user_id: str,
        role: str,
        user_name: str,
        expires_delta: Optional[timedelta] = None,
    ) -> str:
        payload = TokenPayload(
            email_id=email_id,
            user_id=user_id,
            role=role,
            user_name=user_name,
        )
        return self.create_access_token(payload, expires_delta=expires_delta)

    def decode_access_token(self, token: str) -> Dict[str, Any]:
        try:
            decoded = jwt.decode(
                token, self.secret_key, algorithms=[self.algorithm]
            )
            return decoded
        except jwt.ExpiredSignatureError:
            raise ValueError("Token has expired")
        except jwt.InvalidTokenError as e:
            raise ValueError(f"Invalid token: {str(e)}")

    def decode_refresh_token(self, token: str) -> Dict[str, Any]:
        decoded = self.decode_access_token(token)
        if decoded.get("token_type") != "refresh":
            raise ValueError("Invalid token type. Expected refresh token.")
        return decoded
