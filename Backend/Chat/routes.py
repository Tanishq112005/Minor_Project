from typing import Any, Dict, List
from fastapi import APIRouter, Depends, status
from Chat.controller import ChatController, chat_controller
from Chat.schemas import (
    ChatSessionResponse,
    ChatSessionSummary,
    CreateChatRequest,
    CreateMessageRequest,
    MessageResponse,
    UpdateChatTitleRequest,
)
from middleware.auth_middleware import require_auth
from middleware.rate_limiter import rate_limiter

chat_router = APIRouter(
    prefix="/chat",
    tags=["chat"],
    dependencies=[Depends(require_auth)],
)


@chat_router.post(
    "",
    response_model=ChatSessionResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[
        Depends(rate_limiter(max_requests=10, window_seconds=60, key_prefix="chat_create"))
    ],
)
def create_new_chat(
    chat_in: CreateChatRequest,
    current_user: Dict[str, Any] = Depends(require_auth),
    controller: ChatController = Depends(lambda: chat_controller),
):
    return controller.create_new_chat(current_user["user_id"], chat_in)


@chat_router.get(
    "",
    response_model=List[ChatSessionSummary],
    dependencies=[
        Depends(rate_limiter(max_requests=30, window_seconds=60, key_prefix="chat_list"))
    ],
)
def get_all_user_chats(
    current_user: Dict[str, Any] = Depends(require_auth),
    controller: ChatController = Depends(lambda: chat_controller),
):
    return controller.get_all_user_chats(current_user["user_id"])


@chat_router.get(
    "/{chat_session_id}",
    response_model=ChatSessionResponse,
    dependencies=[
        Depends(rate_limiter(max_requests=30, window_seconds=60, key_prefix="chat_get"))
    ],
)
def get_particular_chat(
    chat_session_id: str,
    current_user: Dict[str, Any] = Depends(require_auth),
    controller: ChatController = Depends(lambda: chat_controller),
):
    return controller.get_particular_chat(chat_session_id, current_user["user_id"])


@chat_router.post(
    "/{chat_session_id}/reload",
    response_model=ChatSessionResponse,
    dependencies=[
        Depends(rate_limiter(max_requests=30, window_seconds=60, key_prefix="chat_reload"))
    ],
)
def reload_chat_session(
    chat_session_id: str,
    current_user: Dict[str, Any] = Depends(require_auth),
    controller: ChatController = Depends(lambda: chat_controller),
):
    """Explicitly reload and synchronize chat session across MongoDB and Redis simultaneously."""
    return controller.reload_and_sync_chat(chat_session_id, current_user["user_id"])


@chat_router.post(
    "/{chat_session_id}/message",
    response_model=ChatSessionResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[
        Depends(rate_limiter(max_requests=25, window_seconds=60, key_prefix="chat_message"))
    ],
)
def create_new_message(
    chat_session_id: str,
    msg_in: CreateMessageRequest,
    current_user: Dict[str, Any] = Depends(require_auth),
    controller: ChatController = Depends(lambda: chat_controller),
):
    return controller.create_new_message(
        chat_session_id, current_user["user_id"], msg_in
    )


@chat_router.patch(
    "/{chat_session_id}/title",
    response_model=MessageResponse,
    dependencies=[
        Depends(rate_limiter(max_requests=10, window_seconds=60, key_prefix="chat_title"))
    ],
)
def update_chat_title(
    chat_session_id: str,
    title_in: UpdateChatTitleRequest,
    current_user: Dict[str, Any] = Depends(require_auth),
    controller: ChatController = Depends(lambda: chat_controller),
):
    return controller.update_chat_title(
        chat_session_id, current_user["user_id"], title_in
    )


@chat_router.delete(
    "/{chat_session_id}",
    response_model=MessageResponse,
    dependencies=[
        Depends(rate_limiter(max_requests=10, window_seconds=60, key_prefix="chat_delete"))
    ],
)
def delete_chat(
    chat_session_id: str,
    current_user: Dict[str, Any] = Depends(require_auth),
    controller: ChatController = Depends(lambda: chat_controller),
):
    return controller.delete_chat(chat_session_id, current_user["user_id"])


@chat_router.delete(
    "",
    response_model=MessageResponse,
    dependencies=[
        Depends(rate_limiter(max_requests=3, window_seconds=60, key_prefix="chat_delete_all"))
    ],
)
def delete_all_user_chats(
    current_user: Dict[str, Any] = Depends(require_auth),
    controller: ChatController = Depends(lambda: chat_controller),
):
    return controller.delete_all_user_chats(current_user["user_id"])
