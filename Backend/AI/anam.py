import os
from typing import List, Optional
import httpx
from dotenv import load_dotenv
from fastapi import HTTPException, status
from pydantic import BaseModel, Field


DEFAULT_ANAM_AVATAR_ID = "edf6fdcb-acab-44b8-b974-ded72665ee26"  # Mia (studio)
DEFAULT_ANAM_VOICE_ID = "35379b19-0467-5cc3-b2c0-8bbce46ccad3"   # Alisha - Soft and Engaging (IN, expressive)
DEFAULT_ANAM_AVATAR_MODEL = "cara-4-latest"
DEFAULT_ANAM_STYLE_PROMPT = (
    "Warm, poised, and attentive university advisor with natural eye contact, "
    "subtle composed nods, relaxed blinking, and clear confident expression."
)
DEFAULT_ANAM_EXPRESSIVITY = 0.68


class AnamAvatarPreset(BaseModel):
    """Curated realistic Cara 4 avatar and expressive voice preset."""

    id: str
    name: str
    role: str
    avatarId: str
    voiceId: str
    avatarModel: str
    imageUrl: str
    stylePrompt: str


ANAM_AVATAR_PRESETS: List[AnamAvatarPreset] = [
    AnamAvatarPreset(
        id="mitra-mia",
        name="Mia · Studio",
        role="Campus Concierge",
        avatarId="edf6fdcb-acab-44b8-b974-ded72665ee26",
        voiceId="35379b19-0467-5cc3-b2c0-8bbce46ccad3",
        avatarModel=DEFAULT_ANAM_AVATAR_MODEL,
        imageUrl="https://lab.anam.ai/api/avatars/edf6fdcb-acab-44b8-b974-ded72665ee26/image/landscape?v=c974e95003a85dd3",
        stylePrompt=DEFAULT_ANAM_STYLE_PROMPT,
    ),
    AnamAvatarPreset(
        id="mitra-layla",
        name="Layla · Office",
        role="Academic Advisor",
        avatarId="ae2ea8c1-db28-47e3-b6ea-493e4ed3c554",
        voiceId="9010c2b2-4fc0-11f1-84b0-52bacf74fa75",
        avatarModel=DEFAULT_ANAM_AVATAR_MODEL,
        imageUrl="https://lab.anam.ai/api/avatars/ae2ea8c1-db28-47e3-b6ea-493e4ed3c554/image/landscape",
        stylePrompt=(
            "Composed, empathetic academic counselor with steady eye contact, "
            "warm welcoming smile, and attentive listening posture."
        ),
    ),
    AnamAvatarPreset(
        id="mitra-cara",
        name="Cara · Campus",
        role="Student Guide",
        avatarId="30fa96d0-26c4-4e55-94a0-517025942e18",
        voiceId="e76bbbfb-4db2-529c-b001-ae34c2b066bd",
        avatarModel=DEFAULT_ANAM_AVATAR_MODEL,
        imageUrl="https://lab.anam.ai/api/avatars/30fa96d0-26c4-4e55-94a0-517025942e18/image/landscape",
        stylePrompt=(
            "Friendly, articulate student guide with natural conversational "
            "expressions, gentle nods, and approachable energy."
        ),
    ),
    AnamAvatarPreset(
        id="mitra-simon",
        name="Prof. Simon",
        role="Technical Mentor",
        avatarId="9ed85ab6-595b-4491-8f55-94379560e1cf",
        voiceId="8fb06fa2-4fc0-11f1-84b0-52bacf74fa75",
        avatarModel=DEFAULT_ANAM_AVATAR_MODEL,
        imageUrl="https://lab.anam.ai/api/avatars/9ed85ab6-595b-4491-8f55-94379560e1cf/image/landscape",
        stylePrompt=(
            "Thoughtful, authoritative technical professor with calm measured "
            "cadence, subtle reassuring smile, and focused eye contact."
        ),
    ),
    AnamAvatarPreset(
        id="mitra-robert",
        name="Dr. Robert",
        role="Executive Advisor",
        avatarId="8bbf1f70-c286-4da9-8bd7-e99fcf9834a6",
        voiceId="c48da1d3-5050-11f1-9076-5e955d484d11",
        avatarModel=DEFAULT_ANAM_AVATAR_MODEL,
        imageUrl="https://lab.anam.ai/api/avatars/8bbf1f70-c286-4da9-8bd7-e99fcf9834a6/image/landscape",
        stylePrompt=(
            "Distinguished, calm institutional leader with composed posture, "
            "assured eye contact, and refined professional warmth."
        ),
    ),
]


class AnamSessionRequest(BaseModel):
    """Optional overrides when requesting a live Anam avatar session token."""

    preset_id: Optional[str] = Field(None, description="Curated preset identifier")
    avatar_id: Optional[str] = Field(None, description="Explicit Anam avatar ID")
    voice_id: Optional[str] = Field(None, description="Explicit Anam voice ID")
    avatar_model: Optional[str] = Field(None, description="Anam rendering model (e.g. cara-4-latest)")
    expressivity: Optional[float] = Field(None, ge=0.0, le=1.0, description="Director Notes expressivity (0-1)")


class AnamSessionResponse(BaseModel):
    """Response containing a short-lived Anam AI session token."""

    sessionToken: str
    avatarId: Optional[str] = None
    voiceId: Optional[str] = None
    avatarModel: Optional[str] = None


def _resolve_preset(preset_id: Optional[str]) -> Optional[AnamAvatarPreset]:
    if not preset_id:
        return None
    for preset in ANAM_AVATAR_PRESETS:
        if preset.id == preset_id:
            return preset
    return None


def get_anam_presets() -> List[AnamAvatarPreset]:
    """Return curated photorealistic Cara 4 avatar presets."""
    return ANAM_AVATAR_PRESETS


def create_anam_session_token(
    avatar_id: Optional[str] = None,
    voice_id: Optional[str] = None,
    avatar_model: Optional[str] = None,
    expressivity: Optional[float] = None,
    preset_id: Optional[str] = None,
) -> AnamSessionResponse:
    """Exchange ANAM_API_KEY for a short-lived Anam WebRTC session token (Customer-managed LLM)."""
    load_dotenv(override=True)
    api_key = os.getenv("ANAM_API_KEY", "").strip()
    if not api_key or api_key == "your_anam_api_key_here":
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="ANAM_API_KEY is not configured in Backend/.env",
        )

    preset = _resolve_preset(preset_id)

    resolved_avatar_id = (
        avatar_id
        or (preset.avatarId if preset else None)
        or os.getenv("ANAM_AVATAR_ID")
        or DEFAULT_ANAM_AVATAR_ID
    ).strip()
    resolved_voice_id = (
        voice_id
        or (preset.voiceId if preset else None)
        or os.getenv("ANAM_VOICE_ID")
        or DEFAULT_ANAM_VOICE_ID
    ).strip()
    resolved_avatar_model = (
        avatar_model
        or (preset.avatarModel if preset else None)
        or os.getenv("ANAM_AVATAR_MODEL")
        or DEFAULT_ANAM_AVATAR_MODEL
    ).strip()

    try:
        env_expressivity = float(os.getenv("ANAM_EXPRESSIVITY", str(DEFAULT_ANAM_EXPRESSIVITY)))
    except ValueError:
        env_expressivity = DEFAULT_ANAM_EXPRESSIVITY

    resolved_expressivity = max(
        0.0,
        min(1.0, expressivity if expressivity is not None else env_expressivity),
    )
    style_prompt = (
        preset.stylePrompt
        if preset
        else os.getenv("ANAM_STYLE_PROMPT") or DEFAULT_ANAM_STYLE_PROMPT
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
            "avatarModel": resolved_avatar_model,
            "voiceId": resolved_voice_id,
            "llmId": "CUSTOMER_CLIENT_V1",
            "directorNotes": {
                "customStylePrompt": style_prompt,
                "expressivity": resolved_expressivity,
            },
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

    return AnamSessionResponse(
        sessionToken=token,
        avatarId=resolved_avatar_id,
        voiceId=resolved_voice_id,
        avatarModel=resolved_avatar_model,
    )
