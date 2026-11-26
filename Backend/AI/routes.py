from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import StreamingResponse
from AI.controller import AIController, ai_controller
from AI.state import AIChatRequest, AIChatResponse, SeedKnowledgeResponse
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
    controller: AIController = Depends(lambda: ai_controller),
):
    """Chat synchronously with Mitra - the IIIT Bhagalpur AI Assistant."""
    return controller.chat(payload=payload)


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
    controller: AIController = Depends(lambda: ai_controller),
):
    """Stream real-time SSE responses from Mitra via POST."""
    return controller.chat_stream(payload=payload)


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
    controller: AIController = Depends(lambda: ai_controller),
):
    """Stream real-time SSE responses compatible with native EventSource in browsers."""
    payload = AIChatRequest(
        message=message,
        session_id=session_id,
        user_name=user_name,
    )
    return controller.chat_stream(payload=payload)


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
