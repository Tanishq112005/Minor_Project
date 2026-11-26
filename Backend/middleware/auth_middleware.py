import logging
from typing import Any, Dict, List, Optional
from fastapi import Header, HTTPException, Request, status
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response

logger = logging.getLogger(__name__)

_jwt_service = None


def get_jwt_service():
    global _jwt_service
    if _jwt_service is None:
        from Auth.jwt import JWT

        _jwt_service = JWT()
    return _jwt_service


class AuthMiddleware(BaseHTTPMiddleware):

    async def dispatch(self, request: Request, call_next) -> Response:
        authorization: Optional[str] = request.headers.get("Authorization")
        request.state.user = None

        if authorization:
            parts = authorization.split()
            if len(parts) == 2 and parts[0].lower() == "bearer":
                token = parts[1]
                try:
                    jwt_svc = get_jwt_service()
                    payload = jwt_svc.decode_access_token(token)
                    request.state.user = payload
                except Exception as e:
                    logger.debug(f"AuthMiddleware token decode failed: {e}")

        response = await call_next(request)
        return response


def get_current_user_payload(
    request: Request,
    authorization: Optional[str] = Header(None),
) -> Dict[str, Any]:
    if hasattr(request.state, "user") and request.state.user is not None:
        return request.state.user

    if not authorization:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authorization header missing",
            headers={"WWW-Authenticate": "Bearer"},
        )

    parts = authorization.split()
    if len(parts) != 2 or parts[0].lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authorization header format. Expected 'Bearer <token>'",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = parts[1]
    try:
        jwt_svc = get_jwt_service()
        payload = jwt_svc.decode_access_token(token)
        request.state.user = payload
        return payload
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e),
            headers={"WWW-Authenticate": "Bearer"},
        )


require_auth = get_current_user_payload


def get_optional_user_payload(
    request: Request,
    authorization: Optional[str] = Header(None),
) -> Optional[Dict[str, Any]]:
    if hasattr(request.state, "user") and request.state.user is not None:
        return request.state.user

    if not authorization:
        return None

    parts = authorization.split()
    if len(parts) == 2 and parts[0].lower() == "bearer":
        token = parts[1]
        try:
            jwt_svc = get_jwt_service()
            payload = jwt_svc.decode_access_token(token)
            request.state.user = payload
            return payload
        except Exception:
            return None
    return None


optional_auth = get_optional_user_payload


def require_role(allowed_roles: List[str]):
    def role_checker(
        current_user: Dict[str, Any] = Header(None),
        request: Request = None,
    ):
        user = getattr(request.state, "user", None)
        if not user:
            user = get_current_user_payload(request, request.headers.get("Authorization"))

        user_role = user.get("role", "user")
        if user_role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access forbidden: role '{user_role}' not permitted",
            )
        return user

    return role_checker
