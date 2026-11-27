import logging
import os
import time
from typing import Any, Optional
from dotenv import load_dotenv
import redis

# Load from current directory and Backend/.env if running from parent
load_dotenv()
_backend_env = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".env"))
if os.path.exists(_backend_env):
    load_dotenv(_backend_env, override=False)

logger = logging.getLogger(__name__)


class RedisClient:
    """Production Redis Client connecting directly via host, port, db, and password parameters.

    Does not require a REDIS_URL. Provides dynamic environment variable resolution and
    seamless in-memory fallback if the Redis server is unreachable.
    """

    def __init__(
        self,
        host: Optional[str] = None,
        port: Optional[int] = None,
        db: Optional[int] = None,
        password: Optional[str] = None,
        ssl: Optional[bool] = None,
    ):
        self._host_arg = host
        self._port_arg = port
        self._db_arg = db
        self._password_arg = password
        self._ssl_arg = ssl

        self._client: Optional[redis.Redis] = None
        self._connected: Optional[bool] = None
        self._last_failed_time: float = 0.0
        self._retry_cooldown_seconds: float = 5.0
        self._memory_cache: dict[str, tuple[Any, Optional[float]]] = {}

    @property
    def host(self) -> str:
        return self._host_arg or os.getenv("REDIS_HOST", "127.0.0.1")

    @property
    def port(self) -> int:
        return int(self._port_arg or os.getenv("REDIS_PORT", 6379))

    @property
    def db(self) -> int:
        return int(self._db_arg if self._db_arg is not None else os.getenv("REDIS_DB", 0))

    @property
    def password(self) -> Optional[str]:
        return self._password_arg or os.getenv("REDIS_PASSWORD") or None

    @property
    def ssl(self) -> bool:
        if self._ssl_arg is not None:
            return self._ssl_arg
        return os.getenv("REDIS_SSL", "false").lower() in ("true", "1", "yes")

    def get_client(self) -> Optional[redis.Redis]:
        """Retrieve connected redis.Redis client or attempt connection without REDIS_URL."""
        if self._client is not None and self._connected is True:
            return self._client

        now = time.time()
        # Prevent tight reconnect loops if recently failed
        if self._connected is False and (now - self._last_failed_time) < self._retry_cooldown_seconds:
            return None

        current_host = self.host
        current_port = self.port
        current_db = self.db
        current_password = self.password
        current_ssl = self.ssl

        try:
            logger.info(
                f"Connecting to Redis at {current_host}:{current_port} (db={current_db}, ssl={current_ssl})..."
            )
            client = redis.Redis(
                host=current_host,
                port=current_port,
                db=current_db,
                password=current_password,
                ssl=current_ssl,
                decode_responses=True,
                socket_connect_timeout=3.0,
                socket_timeout=3.0,
            )
            client.ping()
            self._client = client
            self._connected = True
            logger.info(f"Successfully connected to Redis at {current_host}:{current_port} (without REDIS_URL).")
            return self._client
        except Exception as e:
            self._connected = False
            self._last_failed_time = now
            logger.warning(
                f"Redis server at {current_host}:{current_port} not reachable ({e}). Using in-memory store."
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
