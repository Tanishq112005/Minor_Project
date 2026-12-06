import os
from typing import Optional
import httpx
from dotenv import load_dotenv
from fastapi import HTTPException, status
from pydantic import BaseModel


DEFAULT_ANAM_AVATAR_ID = "edf6fdcb-acab-44b8-b974-ded72665ee26"  # Mia (studio)
DEFAULT_ANAM_VOICE_ID = "de23e340-1416-4dd8-977d-065a7ca11697"   # Lucy - Fresh & Casual


class AnamSessionResponse(BaseModel):
    """Response containing a short-lived Anam AI session token."""

    sessionToken: str


def create_anam_session_token(
    avatar_id: Optional[str] = None,
    voice_id: Optional[str] = None,
) -> AnamSessionResponse:
    """Exchange ANAM_API_KEY for a short-lived Anam WebRTC session token (Customer-managed LLM)."""
    load_dotenv(override=True)
    api_key = os.getenv("ANAM_API_KEY", "").strip()
    if not api_key or api_key == "your_anam_api_key_here":
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="ANAM_API_KEY is not configured in Backend/.env",
        )

    resolved_avatar_id = (
        avatar_id or os.getenv("ANAM_AVATAR_ID") or DEFAULT_ANAM_AVATAR_ID
    ).strip()
    resolved_voice_id = (
        voice_id or os.getenv("ANAM_VOICE_ID") or DEFAULT_ANAM_VOICE_ID
    ).strip()

    url = "https://api.anam.ai/v1/auth/session-token"
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
    }
    payload = {
        "personaConfig": {
            "name": "Mitra",
            "avatarId": resolved_avatar_id,
            "voiceId": resolved_voice_id,
            "llmId": "CUSTOMER_CLIENT_V1",
        }
    }

    with httpx.Client(timeout=30.0) as client:
        response = client.post(url, headers=headers, json=payload)

    if response.status_code not in (200, 201):
        raise HTTPException(
            status_code=response.status_code,
            detail=f"Anam session error: {response.text}",
        )

    data = response.json()
    token = data.get("sessionToken")
    if not token:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Anam did not return a sessionToken",
        )

    return AnamSessionResponse(sessionToken=token)
