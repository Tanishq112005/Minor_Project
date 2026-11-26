import logging
import time
from typing import Any, Dict, Optional, Tuple
from uuid import uuid4
from fastapi import HTTPException, Request, status
from config.redis_client import redis_client

logger = logging.getLogger(__name__)


class SlidingWindowRateLimiter:
    """Sliding Window Log Rate Limiter Algorithm.

    Uses Redis Sorted Sets (ZSET) to track request timestamps with exact precision:
    1. Key: ratelimit:{identifier}
    2. Remove timestamps older than (current_time - window_seconds) via ZREMRANGEBYSCORE.
    3. Count remaining requests within the current window via ZCARD.
    4. If count >= max_requests:
         Fetch oldest timestamp in window to compute Retry-After.
         Raise HTTP 429 Too Many Requests.
    5. If count < max_requests:
         Add current timestamp (ZADD) and set key TTL (EXPIRE).
         Allow request to proceed.
    """

    def __init__(self, redis_instance=None):
        self.redis = redis_instance or redis_client
        self._memory_logs: Dict[str, list[float]] = {}

    def is_rate_limited(
        self,
        key: str,
        max_requests: int = 3,
        window_seconds: int = 60,
    ) -> Tuple[bool, int, int]:
        client = self.redis.get_client()
        now = time.time()
        window_start = now - window_seconds

        # 1. Primary Engine: Redis Sorted Sets (ZSET)
        if client:
            try:
                redis_key = f"ratelimit:{key}"
                pipe = client.pipeline()
                # Step 1: Evict elements outside the sliding window
                pipe.zremrangebyscore(redis_key, "-inf", window_start)
                # Step 2: Count requests in the current sliding window
                pipe.zcard(redis_key)
                # Step 3: Fetch oldest request timestamp in window
                pipe.zrange(redis_key, 0, 0, withscores=True)
                results = pipe.execute()

                current_count = results[1]
                oldest_entry = results[2]

                if current_count >= max_requests:
                    oldest_ts = oldest_entry[0][1] if oldest_entry else now
                    retry_after = max(1, int(oldest_ts + window_seconds - now))
                    return True, current_count, retry_after

                # Step 4: Record current request timestamp in the sliding window log
                member_id = f"{now}:{uuid4().hex[:8]}"
                pipe = client.pipeline()
                pipe.zadd(redis_key, {member_id: now})
                pipe.expire(redis_key, window_seconds * 2)
                pipe.execute()

                return False, current_count + 1, 0
            except Exception as e:
                logger.warning(
                    f"Redis sliding window failed ({e}), using in-memory sliding window fallback."
                )

        # 2. In-Memory Sliding Window Log Fallback (for offline dev/tests)
        if key not in self._memory_logs:
            self._memory_logs[key] = []

        # Evict timestamps older than window_start
        self._memory_logs[key] = [
            ts for ts in self._memory_logs[key] if ts > window_start
        ]

        current_count = len(self._memory_logs[key])
        if current_count >= max_requests:
            oldest_ts = self._memory_logs[key][0]
            retry_after = max(1, int(oldest_ts + window_seconds - now))
            return True, current_count, retry_after

        # Record current request timestamp
        self._memory_logs[key].append(now)
        return False, current_count + 1, 0


rate_limiter_instance = SlidingWindowRateLimiter()


def rate_limiter(
    max_requests: int = 3,
    window_seconds: int = 60,
    key_prefix: str = "general",
):
    """FastAPI Dependency for Sliding Window Log Rate Limiting.

    - Authenticated users are tracked per user_id (`user:<user_id>`).
    - Unauthenticated callers are tracked per IP (`ip:<client_ip>`).
    - Exceeding max_requests returns HTTP 429 Too Many Requests with Retry-After header.
    """
    async def dependency(request: Request):
        client_ip = request.client.host if request.client else "unknown_client"
        path = request.url.path

        user = getattr(request.state, "user", None)
        user_identifier = (
            f"user:{user['user_id']}"
            if (user and isinstance(user, dict) and "user_id" in user)
            else f"ip:{client_ip}"
        )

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
                    "message": (
                        f"Rate limit exceeded. Maximum {max_requests} requests "
                        f"allowed per {window_seconds} seconds."
                    ),
                    "retry_after_seconds": retry_after,
                },
                headers={"Retry-After": str(retry_after)},
            )

    return dependency
