import email.message
import logging
import os
import re
import smtplib
from typing import Any, Dict, Optional
from dotenv import load_dotenv
import httpx

load_dotenv()
logger = logging.getLogger(__name__)


class BrevoEmailSender:
    """Production email delivery service supporting:

    1. Brevo (Sendinblue) Transactional REST API v3
    2. Standard SMTP Relay (smtplib with TLS / SSL, e.g. Gmail, Brevo SMTP, Outlook)
    3. Resilient Developer Console Fallback (prints OTP/content if API key is not enabled)
    """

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
            "BREVO_SENDER_NAME", "IIIT Bhagalpur Mitra"
        )

        # Optional Standard SMTP Fallback Configuration
        self.smtp_host = os.getenv("SMTP_HOST", "")
        self.smtp_port = int(os.getenv("SMTP_PORT", 587))
        self.smtp_user = os.getenv("SMTP_USER", "")
        self.smtp_password = os.getenv("SMTP_PASSWORD", "")
        self.smtp_use_tls = os.getenv("SMTP_USE_TLS", "true").lower() in ("true", "1", "yes")

    def _send_via_smtp(
        self,
        to_email: str,
        subject: str,
        html_content: str,
        to_name: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Send email via standard SMTP relay (e.g., Gmail App Password or Brevo SMTP relay)."""
        try:
            msg = email.message.EmailMessage()
            msg["Subject"] = subject
            msg["From"] = f"{self.sender_name} <{self.sender_email}>"
            msg["To"] = f"{to_name} <{to_email}>" if to_name else to_email
            msg.set_content("Please enable HTML to view this notification.")
            msg.add_alternative(html_content, subtype="html")

            logger.info(f"Connecting to SMTP relay {self.smtp_host}:{self.smtp_port}...")
            with smtplib.SMTP(self.smtp_host, self.smtp_port, timeout=10) as server:
                if self.smtp_use_tls:
                    server.starttls()
                if self.smtp_user and self.smtp_password:
                    server.login(self.smtp_user, self.smtp_password)
                server.send_message(msg)

            logger.info(f"Email successfully delivered via SMTP to {to_email}")
            return {"status": "sent", "via": "smtp", "to": to_email}
        except Exception as e:
            logger.error(f"SMTP delivery failed: {e}")
            return {"status": "error", "error": str(e)}

    def _simulate_email_console(
        self,
        to_email: str,
        subject: str,
        html_content: str,
        reason: str,
    ) -> Dict[str, Any]:
        """Log simulated email clearly to console so developer is never blocked by provider errors."""
        # Extract plain text preview first (strips HTML tags & inline CSS colors like #333333)
        clean_text = re.sub(r'<style[^>]*>.*?</style>', ' ', html_content, flags=re.IGNORECASE | re.DOTALL)
        clean_text = re.sub(r'<[^>]+>', ' ', clean_text)
        clean_text = ' '.join(clean_text.split())

        # Extract OTP digits from visible text (or subject)
        otp_match = re.search(r'\b\d{6}\b', clean_text) or re.search(r'\b\d{6}\b', subject)
        otp_code = otp_match.group(0) if otp_match else "N/A"
        clean_text = clean_text[:300]

        print("\n" + "=" * 70)
        print("📨 [EMAIL WORKER SIMULATION FALLBACK]")
        print(f"  To:       {to_email}")
        print(f"  Subject:  {subject}")
        print(f"  Reason:   {reason}")
        if otp_code != "N/A":
            print(f"  🔑 OTP CODE: >>> {otp_code} <<< (valid for 5 minutes)")
        print(f"  Preview:  {clean_text}...")
        print("=" * 70 + "\n")

        return {
            "status": "simulated",
            "reason": reason,
            "to": to_email,
            "subject": subject,
            "otp": otp_code if otp_code != "N/A" else None,
        }

    def send_email(
        self,
        to_email: str,
        subject: str,
        html_content: str,
        to_name: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Send email using Brevo REST API, SMTP relay, or developer simulation."""
        # 1. If standard SMTP is configured, attempt SMTP first
        if self.smtp_host and self.smtp_user:
            res = self._send_via_smtp(to_email, subject, html_content, to_name)
            if res.get("status") == "sent":
                return res
            logger.warning("SMTP delivery failed, falling back to Brevo/Simulation.")

        # 2. Check if Brevo API Key is configured
        if not self.api_key or self.api_key == "your_brevo_api_key_here":
            return self._simulate_email_console(
                to_email, subject, html_content, "Brevo API key not configured in .env"
            )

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
            error_body = e.response.text
            if e.response.status_code == 401 and "not enabled" in error_body.lower():
                logger.warning(
                    f"Brevo API Key is not enabled in Brevo dashboard: {error_body}. "
                    "Falling back to console simulation so you are not blocked."
                )
                return self._simulate_email_console(
                    to_email,
                    subject,
                    html_content,
                    "Brevo API Key is not enabled in your Brevo account dashboard (HTTP 401)",
                )
            logger.error(f"Brevo API error: {e.response.status_code} - {error_body}")
            return self._simulate_email_console(
                to_email, subject, html_content, f"Brevo HTTP {e.response.status_code}: {error_body}"
            )
        except Exception as e:
            logger.error(f"Failed to send email via Brevo: {e}")
            return self._simulate_email_console(
                to_email, subject, html_content, f"Connection error: {e}"
            )


brevo_sender = BrevoEmailSender()
