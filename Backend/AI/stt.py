import os
from typing import Optional
import httpx
from fastapi import HTTPException, UploadFile, status
from AI.state import STTResponse


DEFAULT_STT_MODEL_ID = "scribe_v1"


def transcribe_elevenlabs_stt(
    file: UploadFile,
    language_code: Optional[str] = None,
    model_id: Optional[str] = None,
) -> STTResponse:
    """Transcribe an uploaded audio file using ElevenLabs Speech-to-Text (Scribe)."""
    api_key = os.getenv("ELEVENLABS_API_KEY", "").strip()
    if not api_key or api_key == "your_elevenlabs_api_key_here":
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="ELEVENLABS_API_KEY is not configured in Backend/.env",
        )

    audio_bytes = file.file.read()
    if not audio_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded audio file is empty",
        )

    resolved_model_id = (model_id or os.getenv("ELEVENLABS_STT_MODEL_ID") or DEFAULT_STT_MODEL_ID).strip()
    url = "https://api.elevenlabs.io/v1/speech-to-text"
    headers = {"xi-api-key": api_key}
    data = {"model_id": resolved_model_id}
    if language_code:
        data["language_code"] = language_code.strip()

    files = {
        "file": (
            file.filename or "audio.webm",
            audio_bytes,
            file.content_type or "audio/webm",
        )
    }

    with httpx.Client(timeout=60.0) as client:
        response = client.post(url, headers=headers, data=data, files=files)

    if response.status_code != 200:
        raise HTTPException(
            status_code=response.status_code,
            detail=f"ElevenLabs STT error: {response.text}",
        )

    payload = response.json()
    return STTResponse(
        text=payload.get("text", ""),
        language_code=payload.get("language_code"),
    )
