import json
import logging
import os
from typing import Any, Dict, Optional
from dotenv import load_dotenv
import pika

load_dotenv()
logger = logging.getLogger(__name__)


class RabbitMQClient:

    def __init__(
        self,
        host: Optional[str] = None,
        port: Optional[int] = None,
        user: Optional[str] = None,
        password: Optional[str] = None,
        url: Optional[str] = None,
        queue_name: str = "email_queue",
    ):
        self.url = url or os.getenv("RABBITMQ_URL")
        self.host = host or os.getenv("RABBITMQ_HOST", "localhost")
        self.port = int(port or os.getenv("RABBITMQ_PORT", 5672))
        self.user = user or os.getenv("RABBITMQ_USER", "guest")
        self.password = password or os.getenv("RABBITMQ_PASSWORD", "guest")
        self.default_queue = queue_name

    def _get_connection(self) -> Optional[pika.BlockingConnection]:
        if hasattr(self, "_failed_recently") and self._failed_recently:
            return None
        try:
            if self.url and not self.url.startswith("amqp://guest:guest@localhost"):
                params = pika.URLParameters(self.url)
            else:
                credentials = pika.PlainCredentials(self.user, self.password)
                params = pika.ConnectionParameters(
                    host=self.host,
                    port=self.port,
                    credentials=credentials,
                    connection_attempts=1,
                    socket_timeout=0.5,
                )
            return pika.BlockingConnection(params)
        except Exception as e:
            self._failed_recently = True
            logger.warning(
                f"RabbitMQ connection failed ({e}). Subsequent tasks will use fallback dispatch."
            )
            return None

    def publish(
        self, message: Dict[str, Any], queue_name: Optional[str] = None
    ) -> bool:
        queue = queue_name or self.default_queue
        conn = self._get_connection()
        if not conn:
            logger.info(
                f"[RabbitMQ fallback] Simulating message dispatch to '{queue}': {message.get('type')}"
            )
            return True

        try:
            channel = conn.channel()
            channel.queue_declare(queue=queue, durable=True)
            body = json.dumps(message)
            channel.basic_publish(
                exchange="",
                routing_key=queue,
                body=body,
                properties=pika.BasicProperties(
                    delivery_mode=2,
                    content_type="application/json",
                ),
            )
            conn.close()
            return True
        except Exception as e:
            logger.error(f"Failed to publish to RabbitMQ: {e}")
            return False


rabbitmq_client = RabbitMQClient()
