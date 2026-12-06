from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Body, Depends, File, Form, Query, UploadFile, status
from fastapi.responses import StreamingResponse
from AI.anam import (
    AnamAvatarPreset,
    AnamSessionRequest,
    AnamSessionResponse,
    create_anam_session_token,
    get_anam_presets,
)
from AI.controller import AIController, ai_controller
from AI.state import AIChatRequest, AIChatResponse, SeedKnowledgeResponse, STTResponse, TTSRequest
from AI.stt import transcribe_elevenlabs_stt
from AI.tts import stream_elevenlabs_tts
from Chat.schemas import ChatSessionResponse
from middleware.auth_middleware import optional_auth
from middleware.rate_limiter import rate_limiter

ai_router = APIRouter(prefix="/ai", tags=["ai"])


@ai_router.post(
    "/chat",
    response_model=AIChatResponse,
    status_code=status.HTTP_200_OK,
    dependencies=[
        Depends(rate_limiter(max_requests=30, window_seconds=60, key_prefix="ai_chat"))
    ],
)
def chat_with_ai(
    payload: AIChatRequest,
    current_user: Optional[Dict[str, Any]] = Depends(optional_auth),
    controller: AIController = Depends(lambda: ai_controller),
):
    """Chat synchronously with Mitra - the IIIT Bhagalpur AI Assistant."""
    user_id = current_user.get("user_id") if current_user else None
    return controller.chat(payload=payload, current_user_id=user_id)


@ai_router.post(
    "/chat/stream",
    response_class=StreamingResponse,
    status_code=status.HTTP_200_OK,
    dependencies=[
        Depends(rate_limiter(max_requests=45, window_seconds=60, key_prefix="ai_stream"))
    ],
)
def stream_chat_with_ai_post(
    payload: AIChatRequest,
    current_user: Optional[Dict[str, Any]] = Depends(optional_auth),
    controller: AIController = Depends(lambda: ai_controller),
):
    """Stream real-time SSE responses from Mitra via POST."""
    user_id = current_user.get("user_id") if current_user else None
    return controller.chat_stream(payload=payload, current_user_id=user_id)


@ai_router.get(
    "/chat/stream",
    response_class=StreamingResponse,
    status_code=status.HTTP_200_OK,
    dependencies=[
        Depends(rate_limiter(max_requests=45, window_seconds=60, key_prefix="ai_stream_get"))
    ],
)
def stream_chat_with_ai_get(
    message: str = Query(..., description="User message prompt"),
    session_id: Optional[str] = Query(None, description="Optional session/thread ID"),
    user_name: Optional[str] = Query(None, description="Optional user name"),
    user_id: Optional[str] = Query(None, description="Optional user ID"),
    current_user: Optional[Dict[str, Any]] = Depends(optional_auth),
    controller: AIController = Depends(lambda: ai_controller),
):
    """Stream real-time SSE responses compatible with native EventSource in browsers."""
    uid = current_user.get("user_id") if current_user else user_id
    payload = AIChatRequest(
        message=message,
        session_id=session_id,
        user_name=user_name,
        user_id=uid,
    )
    return controller.chat_stream(payload=payload, current_user_id=uid)


@ai_router.post(
    "/seed-knowledge",
    response_model=SeedKnowledgeResponse,
    status_code=status.HTTP_200_OK,
    dependencies=[
        Depends(rate_limiter(max_requests=10, window_seconds=60, key_prefix="ai_seed"))
    ],
)
def seed_knowledge(
    force: bool = Query(False, description="Force re-indexing of knowledge base"),
    controller: AIController = Depends(lambda: ai_controller),
):
    """Re-index and verify IIIT Bhagalpur facts in vector database."""
    return controller.seed_knowledge(force=force)


@ai_router.get(
    "/session/{session_id}",
    response_model=ChatSessionResponse,
    status_code=status.HTTP_200_OK,
    dependencies=[
        Depends(rate_limiter(max_requests=40, window_seconds=60, key_prefix="ai_session_get"))
    ],
)
@ai_router.get(
    "/session/{session_id}/reload",
    response_model=ChatSessionResponse,
    status_code=status.HTTP_200_OK,
    dependencies=[
        Depends(rate_limiter(max_requests=40, window_seconds=60, key_prefix="ai_session_reload_get"))
    ],
)
@ai_router.post(
    "/session/{session_id}/reload",
    response_model=ChatSessionResponse,
    status_code=status.HTTP_200_OK,
    dependencies=[
        Depends(rate_limiter(max_requests=40, window_seconds=60, key_prefix="ai_session_reload_post"))
    ],
)
def reload_ai_session(
    session_id: str,
    current_user: Optional[Dict[str, Any]] = Depends(optional_auth),
    controller: AIController = Depends(lambda: ai_controller),
):
    """Reload and synchronize session history, simultaneously checking MongoDB and Redis."""
    user_id = current_user.get("user_id") if current_user else None
    return controller.reload_session(session_id=session_id, user_id=user_id)


@ai_router.post(
    "/tts",
    response_class=StreamingResponse,
    status_code=status.HTTP_200_OK,
    dependencies=[
        Depends(rate_limiter(max_requests=30, window_seconds=60, key_prefix="ai_tts"))
    ],
)
def text_to_speech(
    payload: TTSRequest,
    current_user: Optional[Dict[str, Any]] = Depends(optional_auth),
):
    """Convert text to speech using ElevenLabs and stream audio/mpeg."""
    return stream_elevenlabs_tts(
        text=payload.text,
        voice_id=payload.voice_id,
        model_id=payload.model_id,
    )


@ai_router.post(
    "/stt",
    response_model=STTResponse,
    status_code=status.HTTP_200_OK,
    dependencies=[
        Depends(rate_limiter(max_requests=30, window_seconds=60, key_prefix="ai_stt"))
    ],
)
def speech_to_text(
    file: UploadFile = File(..., description="Audio file to transcribe (e.g. webm, wav, mp3)"),
    language_code: Optional[str] = Form(None, description="Optional ISO language code (e.g. en, hi)"),
    current_user: Optional[Dict[str, Any]] = Depends(optional_auth),
):
    """Transcribe speech to text using ElevenLabs Scribe."""
    return transcribe_elevenlabs_stt(file=file, language_code=language_code)


@ai_router.get(
    "/anam-presets",
    response_model=List[AnamAvatarPreset],
    status_code=status.HTTP_200_OK,
    dependencies=[
        Depends(rate_limiter(max_requests=40, window_seconds=60, key_prefix="ai_anam_presets"))
    ],
)
def list_anam_presets(
    current_user: Optional[Dict[str, Any]] = Depends(optional_auth),
):
    """Return curated photorealistic Cara 4 avatar and expressive voice presets."""
    return get_anam_presets()


@ai_router.post(
    "/anam-session",
    response_model=AnamSessionResponse,
    status_code=status.HTTP_200_OK,
    dependencies=[
        Depends(rate_limiter(max_requests=20, window_seconds=60, key_prefix="ai_anam"))
    ],
)
def get_anam_session(
    payload: Optional[AnamSessionRequest] = Body(default=None),
    current_user: Optional[Dict[str, Any]] = Depends(optional_auth),
):
    """Create a short-lived Anam AI session token for synchronized Cara 4 avatar streaming."""
    if payload is None:
        return create_anam_session_token()
    return create_anam_session_token(
        avatar_id=payload.avatar_id,
        voice_id=payload.voice_id,
        avatar_model=payload.avatar_model,
        expressivity=payload.expressivity,
        preset_id=payload.preset_id,
    )
