import logging
import os
from typing import Any, Dict, Optional
from dotenv import load_dotenv
import httpx

load_dotenv()
logger = logging.getLogger(__name__)


class BrevoEmailSender:

    BREVO_API_URL = "https://api.brevo.com/v3/smtp/email"

    def __init__(
        self,
        api_key: Optional[str] = None,
        sender_email: Optional[str] = None,
        sender_name: Optional[str] = None,
    ):
        self.api_key = api_key or os.getenv("BREVO_API_KEY", "")
        self.sender_email = sender_email or os.getenv(
            "BREVO_SENDER_EMAIL", "noreply@minorproject.com"
        )
        self.sender_name = sender_name or os.getenv(
            "BREVO_SENDER_NAME", "Minor Project Auth"
        )

    def send_email(
        self,
        to_email: str,
        subject: str,
        html_content: str,
        to_name: Optional[str] = None,
    ) -> Dict[str, Any]:
        if not self.api_key or self.api_key == "your_brevo_api_key_here":
            logger.info(
                f"[Brevo Mock Sender] Would send email to: {to_email} | Subject: '{subject}'"
            )
            return {
                "status": "simulated",
                "message": "Email delivery simulated (Brevo API key not configured)",
                "to": to_email,
                "subject": subject,
            }

        headers = {
            "accept": "application/json",
            "api-key": self.api_key,
            "content-type": "application/json",
        }

        payload = {
            "sender": {
                "name": self.sender_name,
                "email": self.sender_email,
            },
            "to": [
                {
                    "email": to_email,
                    "name": to_name or to_email,
                }
            ],
            "subject": subject,
            "htmlContent": html_content,
        }

        try:
            with httpx.Client(timeout=10.0) as client:
                response = client.post(
                    self.BREVO_API_URL, headers=headers, json=payload
                )
                response.raise_for_status()
                data = response.json()
                logger.info(f"Brevo email sent successfully to {to_email}")
                return {"status": "sent", "data": data}
        except httpx.HTTPStatusError as e:
            logger.error(
                f"Brevo API error: {e.response.status_code} - {e.response.text}"
            )
            return {"status": "error", "error": e.response.text}
        except Exception as e:
            logger.error(f"Failed to send email via Brevo: {e}")
            return {"status": "error", "error": str(e)}


brevo_sender = BrevoEmailSender()
