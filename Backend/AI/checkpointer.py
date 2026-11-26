import base64
from datetime import datetime, timezone
import json
import logging
import pickle
import uuid
from typing import Any, Dict, List, Optional, Sequence, Tuple
from config.redis_client import redis_client
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage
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


def extract_chat_turns_from_messages(messages_list: List[Any]) -> List[Dict[str, Any]]:
    """Normalize a sequence of LangGraph messages into a list of human-AI chat turns."""
    turns: List[Dict[str, Any]] = []
    current_human: Optional[str] = None
    now = datetime.now(timezone.utc)

    for m in messages_list:
        content = ""
        msg_type = ""
        if hasattr(m, "content"):
            content = str(m.content)
            msg_type = getattr(m, "type", "")
        elif isinstance(m, dict):
            content = str(m.get("content", ""))
            msg_type = str(m.get("type", "") or m.get("role", ""))
        else:
            content = str(m)

        if isinstance(m, HumanMessage) or msg_type in ("human", "user"):
            if current_human is not None:
                turns.append({
                    "human_message": current_human,
                    "ai_response": "",
                    "time_asked": now,
                })
            current_human = content
        elif isinstance(m, AIMessage) or msg_type in ("ai", "assistant"):
            if current_human is not None:
                turns.append({
                    "human_message": current_human,
                    "ai_response": content,
                    "time_asked": now,
                })
                current_human = None
            else:
                turns.append({
                    "human_message": "",
                    "ai_response": content,
                    "time_asked": now,
                })
        else:
            if current_human is not None:
                turns.append({
                    "human_message": current_human,
                    "ai_response": content,
                    "time_asked": now,
                })
                current_human = None

    if current_human is not None:
        turns.append({
            "human_message": current_human,
            "ai_response": "",
            "time_asked": now,
        })

    return turns


class RedisCheckpointSaver(MemorySaver):
    """Redis-backed LangGraph checkpoint saver with in-memory fallback.

    Persists conversation graph states and thread history in Redis keys,
    allowing long-running multi-turn agent sessions to survive server restarts.
    Supports dual-inspection and state restoration on session reload.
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

                raw_bytes = pickle.dumps({
                    "config": config,
                    "checkpoint": checkpoint,
                    "metadata": metadata,
                    "new_versions": new_versions,
                })
                # Base64 encode to safely store in redis even with decode_responses=True
                payload = base64.b64encode(raw_bytes).decode("utf-8")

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
                        raw_bytes = base64.b64decode(data.encode("utf-8")) if isinstance(data, str) else data
                        saved = pickle.loads(raw_bytes)
                        super().put(
                            saved["config"],
                            saved["checkpoint"],
                            saved["metadata"],
                            saved["new_versions"],
                        )
                        return super().get_tuple(config)
                else:
                    # Search all checkpoints registered for this thread
                    index_key = f"{self.key_prefix}:threads:{thread_id}"
                    keys = r.smembers(index_key)
                    if keys:
                        for k in keys:
                            val = r.get(k)
                            if val:
                                raw_bytes = base64.b64decode(val.encode("utf-8")) if isinstance(val, str) else val
                                saved = pickle.loads(raw_bytes)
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

    def get_thread_checkpoint_messages(self, thread_id: str) -> List[Dict[str, Any]]:
        """Retrieve all recorded conversation turns for a thread from memory or Redis.

        Extracts LangGraph messages channel and normalizes into human-AI turn dicts.
        """
        config = {"configurable": {"thread_id": thread_id, "checkpoint_ns": ""}}
        tuple_res = self.get_tuple(config)
        if not tuple_res or not tuple_res.checkpoint:
            return []

        channel_values = tuple_res.checkpoint.get("channel_values", {})
        messages = channel_values.get("messages", [])
        return extract_chat_turns_from_messages(messages)

    def sync_thread_messages(
        self,
        thread_id: str,
        user_name: str = "Student",
        messages: Optional[List[Dict[str, Any]]] = None,
    ) -> bool:
        """Synchronize or restore a list of conversation turns into the Redis checkpointer.

        Rebuilds LangChain messages and persists the state for the thread.
        """
        if not messages:
            return True

        langchain_msgs: List[BaseMessage] = []
        for turn in messages:
            h = turn.get("human_message")
            a = turn.get("ai_response")
            if h:
                langchain_msgs.append(HumanMessage(content=h))
            if a:
                langchain_msgs.append(AIMessage(content=a))

        if not langchain_msgs:
            return True

        checkpoint_ns = ""
        # Clear old checkpoints for this thread in memory so synced state is clean
        if thread_id in self.storage and checkpoint_ns in self.storage[thread_id]:
            self.storage[thread_id][checkpoint_ns].clear()

        # Also clean old keys from Redis index if connected
        r = self._get_redis()
        if r is not None:
            try:
                index_key = f"{self.key_prefix}:threads:{thread_id}"
                old_keys = r.smembers(index_key)
                if old_keys:
                    for k in old_keys:
                        r.delete(k)
                r.delete(index_key)
            except Exception as e:
                logger.debug(f"Redis thread cleanup before sync: {e}")

        # Monotonically increasing timestamp-based checkpoint ID for LangGraph max() key ordering
        ts_now = datetime.now(timezone.utc)
        checkpoint_id = f"{int(ts_now.timestamp() * 1000):014d}_{uuid.uuid4().hex}"
        config = {"configurable": {"thread_id": thread_id, "checkpoint_ns": checkpoint_ns}}
        checkpoint: Checkpoint = {
            "v": 1,
            "id": checkpoint_id,
            "ts": ts_now.isoformat(),
            "channel_values": {
                "messages": langchain_msgs,
                "session_id": thread_id,
                "user_name": user_name,
            },
            "channel_versions": {"messages": len(langchain_msgs)},
            "versions_seen": {},
        }
        metadata: CheckpointMetadata = {
            "source": "sync",
            "step": len(langchain_msgs),
            "writes": {},
        }
        new_versions: ChannelVersions = {"messages": len(langchain_msgs)}

        self.put(config, checkpoint, metadata, new_versions)
        return True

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
