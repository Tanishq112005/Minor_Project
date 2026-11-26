from datetime import datetime, timezone
import json
import logging
import os
from typing import Any, Dict, Optional
from Chat.repostories import ChatRepository, chat_repository
import pika

logger = logging.getLogger(__name__)


class ChatConsumer:
    """Consumer and worker engine for persisting queued chat messages and turns

    from RabbitMQ into the MongoDB Chat collection using ChatRepository.
    """

    def __init__(
        self,
        repository: Optional[ChatRepository] = None,
        queue_name: Optional[str] = None,
    ):
        self.repo = repository or chat_repository
        self.queue_name = queue_name or os.getenv("CHAT_QUEUE_NAME", "chat_queue")

    def process_payload(self, data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Process a single chat persistence task payload and store it in MongoDB Chat collection."""
        chat_session_id = data.get("chat_session_id")
        user_id = data.get("user_id") or "anonymous_student"
        human_message = data.get("human_message", "")
        ai_response = data.get("ai_response", "")
        metadata = data.get("metadata", {})
        time_str = data.get("time_asked")

        if not chat_session_id:
            logger.warning("Received chat task with missing chat_session_id.")
            return None

        # Parse timestamp safely
        if time_str:
            try:
                time_asked = datetime.fromisoformat(time_str)
            except Exception:
                time_asked = datetime.now(timezone.utc)
        else:
            time_asked = datetime.now(timezone.utc)

        message_dict: Dict[str, Any] = {
            "human_message": human_message,
            "ai_response": ai_response,
            "time_asked": time_asked,
        }
        if metadata:
            message_dict["metadata"] = metadata

        # Check if chat session already exists in MongoDB
        existing_chat = self.repo.get_chat_by_id(chat_session_id, user_id=user_id)
        if existing_chat:
            logger.info(
                f"Appending message to existing chat session '{chat_session_id}' for user '{user_id}'"
            )
            saved_chat = self.repo.add_message(
                chat_session_id=chat_session_id,
                user_id=user_id,
                message_dict=message_dict,
            )
        else:
            # Generate title from first human message
            clean_msg = human_message.strip()
            if len(clean_msg) > 40:
                title = clean_msg[:37] + "..."
            elif clean_msg:
                title = clean_msg
            else:
                title = "AI Chat Session"

            logger.info(
                f"Creating new chat session '{chat_session_id}' titled '{title}' for user '{user_id}'"
            )
            saved_chat = self.repo.create_chat(
                user_id=user_id,
                title=title,
                initial_messages=[message_dict],
                chat_session_id=chat_session_id,
            )

        # Remove from Redis once safely persisted in MongoDB database
        try:
            from AI.checkpointer import checkpointer

            checkpointer.delete_thread(chat_session_id)
            from config.redis_client import redis_client

            redis_client.delete_key(f"chat:transient:{chat_session_id}")
            redis_client.delete_key(f"chat:session:{chat_session_id}")
            logger.info(
                f"Removed session '{chat_session_id}' from Redis after persisting to MongoDB."
            )
        except Exception as e:
            logger.debug(f"Redis removal notice: {e}")

        return saved_chat

    def process_message(self, ch, method, properties, body):
        """Pika callback to consume, persist, and acknowledge RabbitMQ messages."""
        try:
            data = json.loads(body.decode("utf-8"))
            logger.info(
                f"Chat consumer received task: session='{data.get('chat_session_id')}', user='{data.get('user_id')}'"
            )
            self.process_payload(data)
            ch.basic_ack(delivery_tag=method.delivery_tag)
        except Exception as e:
            logger.error(f"Error processing chat persistence task: {e}")
            ch.basic_nack(delivery_tag=method.delivery_tag, requeue=False)

    def drain_fallback_queue(self, producer=None) -> int:
        """Helper to drain all in-memory fallback messages from chat producer.

        Useful for unit tests or environments where RabbitMQ runs in fallback mode.
        """
        if producer is None:
            from Chat.chat_producer import chat_producer
            producer = chat_producer

        tasks = producer.get_pending_fallback()
        count = 0
        for task in tasks:
            self.process_payload(task)
            count += 1
        producer.clear_fallback()
        logger.info(f"Drained {count} chat persistence tasks from fallback queue.")
        return count

    def start_worker(self):
        """Start the blocking RabbitMQ worker loop listening on chat_queue."""
        rabbitmq_url = os.getenv("RABBITMQ_URL")
        rabbitmq_host = os.getenv("RABBITMQ_HOST", "localhost")
        rabbitmq_port = int(os.getenv("RABBITMQ_PORT", 5672))
        rabbitmq_user = os.getenv("RABBITMQ_USER", "guest")
        rabbitmq_password = os.getenv("RABBITMQ_PASSWORD", "guest")

        logger.info(f"Connecting to RabbitMQ on queue '{self.queue_name}'...")
        try:
            if rabbitmq_url and not rabbitmq_url.startswith(
                "amqp://guest:guest@localhost"
            ):
                params = pika.URLParameters(rabbitmq_url)
            else:
                credentials = pika.PlainCredentials(rabbitmq_user, rabbitmq_password)
                params = pika.ConnectionParameters(
                    host=rabbitmq_host,
                    port=rabbitmq_port,
                    credentials=credentials,
                )

            connection = pika.BlockingConnection(params)
            channel = connection.channel()
            channel.queue_declare(queue=self.queue_name, durable=True)
            channel.basic_qos(prefetch_count=1)
            channel.basic_consume(
                queue=self.queue_name,
                on_message_callback=self.process_message,
            )

            logger.info(
                f"[*] Chat consumer worker started. Listening on '{self.queue_name}'..."
            )
            channel.start_consuming()
        except KeyboardInterrupt:
            logger.info("Chat consumer worker stopped by user.")
        except Exception as e:
            logger.error(f"RabbitMQ chat consumer failed to start: {e}")


chat_consumer = ChatConsumer()
