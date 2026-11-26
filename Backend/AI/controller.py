import logging
from typing import Optional
from fastapi.responses import StreamingResponse
from AI.agent import run_agent, run_agent_stream, seed_iiit_bhagalpur_knowledge
from AI.state import AIChatRequest, AIChatResponse, SeedKnowledgeResponse

logger = logging.getLogger(__name__)


class AIController:
    """Class-based controller for AI agent operations and SSE streaming."""

    def chat(
        self,
        payload: AIChatRequest,
        default_user_name: Optional[str] = None,
        current_user_id: Optional[str] = None,
    ) -> AIChatResponse:
        """Handle synchronous chat request returning full markdown response."""
        uname = payload.user_name or default_user_name or "Student"
        uid = payload.user_id or current_user_id or uname
        result = run_agent(
            message=payload.message,
            session_id=payload.session_id,
            user_name=uname,
            user_id=uid,
        )
        return AIChatResponse(
            response=result["response"],
            session_id=result["session_id"],
            user_name=result["user_name"],
            sources=result.get("sources"),
            model=result.get("model", "google/gemini-2.0-flash-exp:free"),
        )

    def chat_stream(
        self,
        payload: AIChatRequest,
        default_user_name: Optional[str] = None,
        current_user_id: Optional[str] = None,
    ) -> StreamingResponse:
        """Handle real-time SSE (Server-Sent Events) streaming response."""
        uname = payload.user_name or default_user_name or "Student"
        uid = payload.user_id or current_user_id or uname
        generator = run_agent_stream(
            message=payload.message,
            session_id=payload.session_id,
            user_name=uname,
            user_id=uid,
        )
        return StreamingResponse(
            generator,
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",
                "Content-Type": "text/event-stream; charset=utf-8",
            },
        )

    def seed_knowledge(self, force: bool = False) -> SeedKnowledgeResponse:
        """Index IIIT Bhagalpur facts into vector database."""
        count = seed_iiit_bhagalpur_knowledge(force=force)
        return SeedKnowledgeResponse(
            status="success",
            documents_indexed=count,
            namespace="iiit_bhagalpur",
        )

    def reload_session(
        self,
        session_id: str,
        user_id: Optional[str] = None,
    ):
        """Simultaneously check and sync MongoDB and Redis checkpointer for an AI session."""
        from Chat.controller import chat_controller
        uid = user_id or "anonymous_student"
        return chat_controller.reload_and_sync_chat(session_id, uid)


ai_controller = AIController()
