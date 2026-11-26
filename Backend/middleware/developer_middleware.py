import logging
import os
import time
from typing import Any, Callable, Dict, Optional, Tuple
from uuid import uuid4
from dotenv import load_dotenv
from fastapi import Header, HTTPException, Request, status
from config.redis_client import redis_client

load_dotenv()
logger = logging.getLogger(__name__)

DEVELOPER_API_KEY = os.getenv("DEVELOPER_API_KEY", "dev_secret_key_2026_xyz")


class SlidingWindowRateLimiter:

    def __init__(self, redis_instance=None):
        self.redis = redis_instance or redis_client
        self._memory_logs: Dict[str, list[float]] = {}

    def is_rate_limited(
        self,
        key: str,
        max_requests: int = 3,
        window_seconds: int = 60,
    ) -> Tuple[bool, int, int]:
        now = time.time()
        window_start = now - window_seconds
        client = self.redis.get_client()

        if client:
            try:
                redis_key = f"ratelimit:{key}"
                pipe = client.pipeline()
                # 1. Remove elements older than window_start
                pipe.zremrangebyscore(redis_key, "-inf", window_start)
                # 2. Get current count in window
                pipe.zcard(redis_key)
                # 3. Get oldest timestamp in window for Retry-After calculation
                pipe.zrange(redis_key, 0, 0, withscores=True)
                results = pipe.execute()

                current_count = results[1]
                oldest_entry = results[2]

                if current_count >= max_requests:
                    oldest_ts = oldest_entry[0][1] if oldest_entry else now
                    retry_after = max(1, int(oldest_ts + window_seconds - now))
                    return True, current_count, retry_after

                # Add current request to the sliding window log
                member_id = f"{now}:{uuid4().hex[:8]}"
                pipe = client.pipeline()
                pipe.zadd(redis_key, {member_id: now})
                pipe.expire(redis_key, window_seconds * 2)
                pipe.execute()

                return False, current_count + 1, 0
            except Exception as e:
                logger.warning(
                    f"Redis sliding window failed ({e}), using in-memory fallback."
                )

        # In-Memory Sliding Window Log Fallback
        if key not in self._memory_logs:
            self._memory_logs[key] = []

        # Prune timestamps older than window_start
        self._memory_logs[key] = [
            ts for ts in self._memory_logs[key] if ts > window_start
        ]

        current_count = len(self._memory_logs[key])
        if current_count >= max_requests:
            oldest_ts = self._memory_logs[key][0]
            retry_after = max(1, int(oldest_ts + window_seconds - now))
            return True, current_count, retry_after

        self._memory_logs[key].append(now)
        return False, current_count + 1, 0


rate_limiter_instance = SlidingWindowRateLimiter()


def rate_limiter(
    max_requests: int = 3,
    window_seconds: int = 60,
    key_prefix: str = "general",
):
    async def dependency(request: Request):
        client_ip = request.client.host if request.client else "unknown_client"
        path = request.url.path

        # If user is authenticated, rate limit per user_id; otherwise per IP
        user = getattr(request.state, "user", None)
        user_identifier = f"user:{user['user_id']}" if (user and isinstance(user, dict) and "user_id" in user) else f"ip:{client_ip}"

        email = request.headers.get("X-Target-Email", "")
        identifier = f"{key_prefix}:{path}:{user_identifier}"
        if email:
            identifier += f":email:{email}"

        is_limited, count, retry_after = rate_limiter_instance.is_rate_limited(
            key=identifier,
            max_requests=max_requests,
            window_seconds=window_seconds,
        )

        if is_limited:
            logger.warning(
                f"Rate limit exceeded for {identifier}: {count}/{max_requests} in {window_seconds}s"
            )
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail={
                    "error": "Too Many Requests",
                    "message": f"Rate limit exceeded. Maximum {max_requests} requests allowed per {window_seconds} seconds.",
                    "retry_after_seconds": retry_after,
                },
                headers={"Retry-After": str(retry_after)},
            )

    return dependency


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
