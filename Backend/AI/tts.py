import os
from typing import Iterator, Optional
import httpx
from fastapi import HTTPException, status
from fastapi.responses import StreamingResponse


DEFAULT_VOICE_ID = "CwhRBWXzGAHq8TQ4Fs17"
DEFAULT_MODEL_ID = "eleven_multilingual_v2"


def stream_elevenlabs_tts(
    text: str,
    voice_id: Optional[str] = None,
    model_id: Optional[str] = None,
) -> StreamingResponse:
    """Stream synthesized speech (audio/mpeg) from ElevenLabs TTS API."""
    api_key = os.getenv("ELEVENLABS_API_KEY", "").strip()
    if not api_key or api_key == "your_elevenlabs_api_key_here":
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="ELEVENLABS_API_KEY is not configured in Backend/.env",
        )

    resolved_voice_id = (voice_id or os.getenv("ELEVENLABS_VOICE_ID") or DEFAULT_VOICE_ID).strip()
    resolved_model_id = (model_id or os.getenv("ELEVENLABS_MODEL_ID") or DEFAULT_MODEL_ID).strip()

    url = f"https://api.elevenlabs.io/v1/text-to-speech/{resolved_voice_id}/stream"
    headers = {
        "xi-api-key": api_key,
        "Content-Type": "application/json",
        "Accept": "audio/mpeg",
    }
    payload = {
        "text": text,
        "model_id": resolved_model_id,
    }

    def audio_generator() -> Iterator[bytes]:
        with httpx.Client(timeout=60.0) as client:
            with client.stream("POST", url, headers=headers, json=payload) as response:
                if response.status_code != 200:
                    error_body = response.read().decode("utf-8", errors="replace")
                    raise HTTPException(
                        status_code=response.status_code,
                        detail=f"ElevenLabs TTS error: {error_body}",
                    )
                for chunk in response.iter_bytes():
                    if chunk:
                        yield chunk

    return StreamingResponse(audio_generator(), media_type="audio/mpeg")
