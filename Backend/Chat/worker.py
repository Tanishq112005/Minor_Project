import logging
import os
import sys
from dotenv import load_dotenv

backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from Chat.chat_consumer import chat_consumer
from config.worker_health import start_worker_health_server

load_dotenv()
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(line_buffering=True)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)

if __name__ == "__main__":
    print("=" * 60)
    print("Starting RabbitMQ Chat Persistence Worker...")
    print("Consuming messages from chat queue and persisting into MongoDB.")
    print("=" * 60)
    start_worker_health_server("chat_worker")
    chat_consumer.start_worker()
