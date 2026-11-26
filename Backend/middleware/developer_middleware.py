import logging
import os
from typing import Any, Dict, Optional
from dotenv import load_dotenv
from fastapi import Header, HTTPException, Request, status
from middleware.rate_limiter import (
    SlidingWindowRateLimiter,
    rate_limiter,
    rate_limiter_instance,
)

load_dotenv()
logger = logging.getLogger(__name__)

DEVELOPER_API_KEY = os.getenv("DEVELOPER_API_KEY", "dev_secret_key_2026_xyz")


def require_developer(
    request: Request,
    x_developer_key: Optional[str] = Header(None),
    authorization: Optional[str] = Header(None),
) -> Dict[str, Any]:
    expected_key = os.getenv("DEVELOPER_API_KEY", DEVELOPER_API_KEY)

    # 1. Check Developer API key header
    if x_developer_key and x_developer_key == expected_key:
        dev_info = {"type": "api_key", "role": "developer", "access": "full"}
        request.state.developer = dev_info
        return dev_info

    # 2. Check JWT token role
    if authorization:
        parts = authorization.split()
        if len(parts) == 2 and parts[0].lower() == "bearer":
            from Auth.jwt import JWT

            try:
                payload = JWT().decode_access_token(parts[1])
                if payload.get("role") in ["developer", "admin"]:
                    request.state.developer = payload
                    return payload
            except Exception:
                pass

    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Forbidden: Developer credentials required. Provide a valid 'X-Developer-Key' or developer token.",
    )


__all__ = [
    "DEVELOPER_API_KEY",
    "require_developer",
    "SlidingWindowRateLimiter",
    "rate_limiter",
    "rate_limiter_instance",
]
