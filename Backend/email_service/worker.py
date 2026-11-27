import logging
import os
import sys
from dotenv import load_dotenv

backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

load_dotenv()
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)

from email_service.consumer import start_consumer

if __name__ == "__main__":
    print("=" * 60)
    print("Starting RabbitMQ Email Notification Worker...")
    print("Consuming email tasks from 'email_queue' and delivering via Brevo.")
    print("=" * 60)
    start_consumer()
