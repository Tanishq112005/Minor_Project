import logging
import os
from typing import Any, Optional
from dotenv import load_dotenv
import redis

load_dotenv()
logger = logging.getLogger(__name__)


class RedisClient:

    def __init__(
        self,
        host: Optional[str] = None,
        port: Optional[int] = None,
        password: Optional[str] = None,
        url: Optional[str] = None,
    ):
        self.url = url or os.getenv("REDIS_URL")
        self.host = host or os.getenv("REDIS_HOST", "127.0.0.1")
        self.port = int(port or os.getenv("REDIS_PORT", 6379))
        self.password = password or os.getenv("REDIS_PASSWORD") or None

        self._client: Optional[redis.Redis] = None
        self._connected: Optional[bool] = None
        self._memory_cache: dict[str, tuple[Any, Optional[float]]] = {}

    def get_client(self) -> Optional[redis.Redis]:
        if self._connected is False:
            return None
        if self._client is not None and self._connected is True:
            return self._client

        try:
            if self.url and not self.url.startswith("redis://localhost"):
                self._client = redis.Redis.from_url(
                    self.url,
                    decode_responses=True,
                    socket_connect_timeout=0.3,
                    socket_timeout=0.3,
                )
            else:
                self._client = redis.Redis(
                    host=self.host,
                    port=self.port,
                    password=self.password,
                    decode_responses=True,
                    socket_connect_timeout=0.3,
                    socket_timeout=0.3,
                )
            self._client.ping()
            self._connected = True
            logger.info("Successfully connected to Redis server.")
            return self._client
        except Exception as e:
            self._connected = False
            logger.warning(
                f"Redis server not reachable ({e}). Using in-memory store for development."
            )
            return None

    def set_value(
        self, key: str, value: str, expiry_seconds: Optional[int] = None
    ) -> bool:
        client = self.get_client()
        if client:
            try:
                if expiry_seconds:
                    return bool(client.setex(key, expiry_seconds, value))
                return bool(client.set(key, value))
            except Exception as e:
                logger.warning(f"Redis set failed ({e}), using memory fallback.")

        import time

        expiry = (time.time() + expiry_seconds) if expiry_seconds else None
        self._memory_cache[key] = (value, expiry)
        return True

    def get_value(self, key: str) -> Optional[str]:
        client = self.get_client()
        if client:
            try:
                val = client.get(key)
                if val is not None:
                    return str(val)
            except Exception as e:
                logger.warning(f"Redis get failed ({e}), using memory fallback.")

        import time

        if key in self._memory_cache:
            val, expiry = self._memory_cache[key]
            if expiry and time.time() > expiry:
                del self._memory_cache[key]
                return None
            return val
        return None

    def delete_key(self, key: str) -> bool:
        deleted = False
        client = self.get_client()
        if client:
            try:
                deleted = bool(client.delete(key))
            except Exception as e:
                logger.warning(f"Redis delete failed: {e}")
        if key in self._memory_cache:
            del self._memory_cache[key]
            deleted = True
        return deleted

    def set_otp(self, email: str, otp: str, expiry_seconds: int = 300) -> bool:
        key = f"otp:{email}"
        return self.set_value(key, otp, expiry_seconds=expiry_seconds)

    def get_otp(self, email: str) -> Optional[str]:
        key = f"otp:{email}"
        return self.get_value(key)

    def delete_otp(self, email: str) -> bool:
        key = f"otp:{email}"
        return self.delete_key(key)


redis_client = RedisClient()
