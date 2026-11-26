import json
import logging
import os
import sys
from dotenv import load_dotenv
import pika

load_dotenv()
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s"
)
logger = logging.getLogger("EmailConsumer")

from email_service.sender import BrevoEmailSender

brevo_sender = BrevoEmailSender()


def process_message(ch, method, properties, body):
    try:
        data = json.loads(body.decode("utf-8"))
        logger.info(
            f"Received email task: type='{data.get('type')}', to='{data.get('to_email')}'"
        )

        to_email = data.get("to_email")
        subject = data.get("subject", "Notification")
        html_content = data.get("html_content", "")
        to_name = data.get("to_name")

        if to_email and html_content:
            result = brevo_sender.send_email(
                to_email=to_email,
                subject=subject,
                html_content=html_content,
                to_name=to_name,
            )
            logger.info(f"Email delivery result: {result.get('status')}")

        ch.basic_ack(delivery_tag=method.delivery_tag)
    except Exception as e:
        logger.error(f"Error processing email task: {e}")
        ch.basic_nack(delivery_tag=method.delivery_tag, requeue=False)


def start_consumer():
    rabbitmq_url = os.getenv("RABBITMQ_URL")
    rabbitmq_host = os.getenv("RABBITMQ_HOST", "localhost")
    rabbitmq_port = int(os.getenv("RABBITMQ_PORT", 5672))
    rabbitmq_user = os.getenv("RABBITMQ_USER", "guest")
    rabbitmq_password = os.getenv("RABBITMQ_PASSWORD", "guest")
    queue_name = "email_queue"

    logger.info("Connecting to RabbitMQ for email consumption...")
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
        channel.queue_declare(queue=queue_name, durable=True)
        channel.basic_qos(prefetch_count=1)
        channel.basic_consume(
            queue=queue_name, on_message_callback=process_message
        )

        logger.info(
            f"[*] Email consumer started. Waiting for messages on '{queue_name}'..."
        )
        channel.start_consuming()
    except KeyboardInterrupt:
        logger.info("Email consumer stopped by user.")
    except Exception as e:
        logger.error(f"RabbitMQ consumer connection failed: {e}")


if __name__ == "__main__":
    start_consumer()
