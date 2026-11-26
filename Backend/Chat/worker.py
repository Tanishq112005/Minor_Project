import logging
import sys
from Chat.chat_consumer import chat_consumer
from dotenv import load_dotenv

load_dotenv()
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)

if __name__ == "__main__":
    print("=" * 60)
    print("Starting RabbitMQ Chat Persistence Worker...")
    print("Consuming messages from chat queue and persisting into MongoDB.")
    print("=" * 60)
    chat_consumer.start_worker()
