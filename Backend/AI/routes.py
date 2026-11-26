from typing import Any, Dict, Optional
from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import StreamingResponse
from AI.controller import AIController, ai_controller
from AI.state import AIChatRequest, AIChatResponse, SeedKnowledgeResponse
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
