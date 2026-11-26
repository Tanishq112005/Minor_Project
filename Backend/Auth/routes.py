from typing import Any, Dict
from fastapi import APIRouter, Depends, Header, HTTPException, status
from Auth.controller import AuthController, auth_controller
from Auth.schemas import (
    ChangePasswordRequest,
    ForgotPasswordRequest,
    GoogleAuthRequest,
    MessageResponse,
    RefreshTokenRequest,
    ResetPasswordRequest,
    SendOtpRequest,
    TokenResponse,
    UserLogin,
    UserResponse,
    UserSignup,
    VerifyOtpRequest,
    VerifyPasswordRequest,
    VerifyPasswordResponse,
)
from middleware.auth_middleware import require_auth
from middleware.developer_middleware import rate_limiter

auth_router = APIRouter(prefix="/auth", tags=["auth"])


@auth_router.post(
    "/signup",
    status_code=status.HTTP_201_CREATED,
    dependencies=[
        Depends(rate_limiter(max_requests=5, window_seconds=60, key_prefix="signup"))
    ],
)
def signup(
    user_in: UserSignup,
    controller: AuthController = Depends(lambda: auth_controller),
):
    return controller.signup(user_in)


@auth_router.post(
    "/register",
    status_code=status.HTTP_201_CREATED,
    include_in_schema=False,
    dependencies=[
        Depends(rate_limiter(max_requests=5, window_seconds=60, key_prefix="signup"))
    ],
)
def register(
    user_in: UserSignup,
    controller: AuthController = Depends(lambda: auth_controller),
):
    return controller.signup(user_in)


@auth_router.post(
    "/login",
    dependencies=[
        Depends(rate_limiter(max_requests=5, window_seconds=60, key_prefix="login"))
    ],
)
def login(
    login_data: UserLogin,
    controller: AuthController = Depends(lambda: auth_controller),
):
    return controller.login(login_data)


@auth_router.post(
    "/refresh-token",
    response_model=TokenResponse,
    dependencies=[
        Depends(rate_limiter(max_requests=10, window_seconds=60, key_prefix="refresh_token"))
    ],
)
def refresh_token(
    refresh_in: RefreshTokenRequest,
    controller: AuthController = Depends(lambda: auth_controller),
):
    return controller.refresh_access_token(refresh_in)


@auth_router.post(
    "/send-otp",
    response_model=MessageResponse,
    dependencies=[
        Depends(rate_limiter(max_requests=3, window_seconds=60, key_prefix="send_otp"))
    ],
)
def send_otp(
    otp_in: SendOtpRequest,
    controller: AuthController = Depends(lambda: auth_controller),
):
    return controller.send_otp(otp_in)


@auth_router.post(
    "/verify-password",
    response_model=VerifyPasswordResponse,
    dependencies=[
        Depends(rate_limiter(max_requests=5, window_seconds=60, key_prefix="verify_password"))
    ],
)
def verify_password(
    verify_in: VerifyPasswordRequest,
    controller: AuthController = Depends(lambda: auth_controller),
):
    return controller.verify_password(verify_in)


@auth_router.post(
    "/forgot-password",
    response_model=MessageResponse,
    dependencies=[
        Depends(rate_limiter(max_requests=3, window_seconds=60, key_prefix="forgot_password"))
    ],
)
def forgot_password(
    forgot_data: ForgotPasswordRequest,
    controller: AuthController = Depends(lambda: auth_controller),
):
    return controller.forgot_password(forgot_data)


@auth_router.post(
    "/verify-otp",
    response_model=MessageResponse,
    dependencies=[
        Depends(rate_limiter(max_requests=5, window_seconds=60, key_prefix="verify_otp"))
    ],
)
def verify_otp(
    verify_data: VerifyOtpRequest,
    controller: AuthController = Depends(lambda: auth_controller),
):
    return controller.verify_otp(verify_data)


@auth_router.post(
    "/reset-password",
    response_model=MessageResponse,
    dependencies=[
        Depends(rate_limiter(max_requests=3, window_seconds=60, key_prefix="reset_password"))
    ],
)
def reset_password(
    reset_data: ResetPasswordRequest,
    controller: AuthController = Depends(lambda: auth_controller),
):
    return controller.reset_password(reset_data)


@auth_router.post(
    "/change-password",
    response_model=MessageResponse,
    dependencies=[
        Depends(rate_limiter(max_requests=5, window_seconds=60, key_prefix="change_password"))
    ],
)
def change_password(
    change_in: ChangePasswordRequest,
    current_user: Dict[str, Any] = Depends(require_auth),
    controller: AuthController = Depends(lambda: auth_controller),
):
    return controller.change_password(current_user["user_id"], change_in)


@auth_router.post(
    "/logout",
    response_model=MessageResponse,
    dependencies=[
        Depends(rate_limiter(max_requests=10, window_seconds=60, key_prefix="logout"))
    ],
)
def logout(
    current_user: Dict[str, Any] = Depends(require_auth),
    controller: AuthController = Depends(lambda: auth_controller),
):
    return controller.logout(current_user["user_id"])


@auth_router.post(
    "/google",
    dependencies=[
        Depends(rate_limiter(max_requests=10, window_seconds=60, key_prefix="google_auth"))
    ],
)
def google_authentication(
    google_data: GoogleAuthRequest,
    controller: AuthController = Depends(lambda: auth_controller),
):
    return controller.google_authentication(google_data)


@auth_router.get(
    "/me",
    dependencies=[
        Depends(rate_limiter(max_requests=30, window_seconds=60, key_prefix="me"))
    ],
)
def get_me(
    current_user: Dict[str, Any] = Depends(require_auth),
    controller: AuthController = Depends(lambda: auth_controller),
):
    return controller.get_current_user(current_user["user_id"] if isinstance(current_user, dict) and "user_id" in current_user else current_user)
