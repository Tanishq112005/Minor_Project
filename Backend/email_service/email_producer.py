import logging
from typing import Any, Dict, Optional
from config.rabbitmq_client import rabbitmq_client
from email_service.format import format_otp_email, format_welcome_email

logger = logging.getLogger(__name__)


class EmailProducer:

    def __init__(self, rabbit_client=None):
        self.client = rabbit_client or rabbitmq_client

    def publish_email(
        self,
        to_email: str,
        subject: str,
        html_content: str,
        to_name: Optional[str] = None,
        email_type: str = "general",
    ) -> bool:
        message: Dict[str, Any] = {
            "type": email_type,
            "to_email": to_email,
            "to_name": to_name or to_email,
            "subject": subject,
            "html_content": html_content,
        }
        logger.info(f"Publishing {email_type} email task for {to_email}")
        return self.client.publish(message)

    def send_otp_email(
        self, to_email: str, otp: str, user_name: str = "User"
    ) -> bool:
        subject = f"{otp} is your verification code"
        html_content = format_otp_email(otp=otp, user_name=user_name)
        return self.publish_email(
            to_email=to_email,
            subject=subject,
            html_content=html_content,
            to_name=user_name,
            email_type="otp_verification",
        )

    def send_welcome_email(
        self, to_email: str, user_name: str = "User"
    ) -> bool:
        subject = "Welcome to Our Platform!"
        html_content = format_welcome_email(user_name=user_name)
        return self.publish_email(
            to_email=to_email,
            subject=subject,
            html_content=html_content,
            to_name=user_name,
            email_type="welcome",
        )


email_producer = EmailProducer()
