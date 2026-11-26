import datetime
import logging
import os
from typing import Any, Dict, List, Optional
from config.rabbitmq_client import rabbitmq_client

logger = logging.getLogger(__name__)


class ChatProducer:
    """Producer for publishing chat messages and multi-turn conversations

    to RabbitMQ queue for asynchronous database persistence in MongoDB.
    """

    def __init__(
        self,
        rabbit_client=None,
        queue_name: Optional[str] = None,
    ):
        self.client = rabbit_client or rabbitmq_client
        self.queue_name = queue_name or os.getenv("CHAT_QUEUE_NAME", "chat_queue")
        self._fallback_queue: List[Dict[str, Any]] = []

    def publish_chat_task(self, message: Dict[str, Any]) -> bool:
        """Publish raw chat payload to RabbitMQ queue with fallback recording."""
        logger.info(
            f"Publishing chat persistence task for session '{message.get('chat_session_id')}', user '{message.get('user_id')}'"
        )
        self._fallback_queue.append(dict(message))
        success = self.client.publish(message, queue_name=self.queue_name)
        return success

    def send_chat_turn(
        self,
        chat_session_id: str,
        user_id: str,
        human_message: str,
        ai_response: str,
        metadata: Optional[Dict[str, Any]] = None,
        time_asked: Optional[datetime.datetime] = None,
    ) -> bool:
        """Publish a completed human-AI interaction turn to the chat persistence queue."""
        timestamp = time_asked or datetime.datetime.now(datetime.timezone.utc)
        message: Dict[str, Any] = {
            "type": "chat_turn",
            "chat_session_id": chat_session_id,
            "user_id": user_id,
            "human_message": human_message,
            "ai_response": ai_response,
            "time_asked": timestamp.isoformat(),
            "metadata": metadata or {},
        }
        return self.publish_chat_task(message)

    def send_chat_message(
        self,
        chat_session_id: str,
        user_id: str,
        human_message: str,
        ai_response: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> bool:
        """Convenience wrapper for standard single message submissions."""
        return self.send_chat_turn(
            chat_session_id=chat_session_id,
            user_id=user_id,
            human_message=human_message,
            ai_response=ai_response or "",
            metadata=metadata,
        )

    def get_pending_fallback(self) -> List[Dict[str, Any]]:
        """Return and drain the in-memory fallback queue for local testing or sync drains."""
        tasks = list(self._fallback_queue)
        return tasks

    def clear_fallback(self) -> None:
        """Clear memory fallback queue."""
        self._fallback_queue.clear()


chat_producer = ChatProducer()
