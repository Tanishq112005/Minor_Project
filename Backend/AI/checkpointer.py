import json
import logging
import pickle
from typing import Any, Dict, List, Optional, Sequence, Tuple
from config.redis_client import redis_client
from langgraph.checkpoint.base import (
    BaseCheckpointSaver,
    ChannelVersions,
    Checkpoint,
    CheckpointMetadata,
    CheckpointTuple,
    RunnableConfig,
)
from langgraph.checkpoint.memory import MemorySaver

logger = logging.getLogger(__name__)


class RedisCheckpointSaver(MemorySaver):
    """Redis-backed LangGraph checkpoint saver with in-memory fallback.

    Persists conversation graph states and thread history in Redis keys,
    allowing long-running multi-turn agent sessions to survive server restarts.
    """

    def __init__(self, key_prefix: str = "langgraph:checkpoint", ttl: int = 86400 * 7):
        super().__init__()
        self.key_prefix = key_prefix
        self.ttl = ttl
        self._redis_connected: Optional[bool] = None

    def _get_redis(self):
        try:
            r = redis_client.get_client()
            if r is not None:
                self._redis_connected = True
                return r
        except Exception as e:
            logger.debug(f"Redis not available for checkpointing: {e}")
        self._redis_connected = False
        return None

    def put(
        self,
        config: RunnableConfig,
        checkpoint: Checkpoint,
        metadata: CheckpointMetadata,
        new_versions: ChannelVersions,
    ) -> RunnableConfig:
        """Save a checkpoint both to memory and Redis."""
        res_config = super().put(config, checkpoint, metadata, new_versions)

        thread_id = config["configurable"].get("thread_id", "default")
        checkpoint_ns = config["configurable"].get("checkpoint_ns", "")
        checkpoint_id = checkpoint["id"]

        r = self._get_redis()
        if r is not None:
            try:
                redis_key = f"{self.key_prefix}:{thread_id}:{checkpoint_ns}:{checkpoint_id}"
                index_key = f"{self.key_prefix}:threads:{thread_id}"

                payload = pickle.dumps({
                    "config": config,
                    "checkpoint": checkpoint,
                    "metadata": metadata,
                    "new_versions": new_versions,
                })
                r.set(redis_key, payload, ex=self.ttl)
                r.sadd(index_key, redis_key)
                r.expire(index_key, self.ttl)
            except Exception as e:
                logger.warning(f"Failed to persist checkpoint to Redis ({e}). Using in-memory store.")

        return res_config

    def get_tuple(self, config: RunnableConfig) -> Optional[CheckpointTuple]:
        """Retrieve a checkpoint from memory or fallback to Redis."""
        # 1. Try memory first
        mem_tuple = super().get_tuple(config)
        if mem_tuple is not None:
            return mem_tuple

        # 2. Try Redis if not found in memory
        r = self._get_redis()
        if r is not None:
            try:
                thread_id = config["configurable"].get("thread_id", "default")
                checkpoint_ns = config["configurable"].get("checkpoint_ns", "")
                checkpoint_id = config["configurable"].get("checkpoint_id")

                if checkpoint_id:
                    redis_key = f"{self.key_prefix}:{thread_id}:{checkpoint_ns}:{checkpoint_id}"
                    data = r.get(redis_key)
                    if data:
                        saved = pickle.loads(data)
                        super().put(
                            saved["config"],
                            saved["checkpoint"],
                            saved["metadata"],
                            saved["new_versions"],
                        )
                        return super().get_tuple(config)
            except Exception as e:
                logger.warning(f"Failed to read checkpoint from Redis ({e}).")

        return None

    def delete_thread(self, thread_id: str) -> None:
        """Delete thread checkpoints from memory and Redis."""
        super().delete_thread(thread_id)
        r = self._get_redis()
        if r is not None:
            try:
                index_key = f"{self.key_prefix}:threads:{thread_id}"
                keys = r.smembers(index_key)
                if keys:
                    for k in keys:
                        r.delete(k)
                r.delete(index_key)
            except Exception as e:
                logger.warning(f"Failed to delete thread from Redis ({e}).")


def get_checkpointer(use_redis: bool = True) -> BaseCheckpointSaver:
    """Return an active checkpointer (Redis-backed with in-memory fallback)."""
    if use_redis:
        try:
            return RedisCheckpointSaver()
        except Exception as e:
            logger.warning(f"Could not initialize Redis checkpointer ({e}). Using MemorySaver.")
    return MemorySaver()


checkpointer = get_checkpointer()
