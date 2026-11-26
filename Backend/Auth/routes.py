from fastapi import APIRouter, Depends, Header, HTTPException, status
from Auth.controller import AuthController, auth_controller
from Auth.schemas import (
    ForgotPasswordRequest,
    GoogleAuthRequest,
    MessageResponse,
    ResetPasswordRequest,
    TokenResponse,
    UserLogin,
    UserResponse,
    UserSignup,
    VerifyOtpRequest,
)
from middleware.developer_middleware import rate_limiter

auth_router = APIRouter(prefix="/auth", tags=["auth"])


def get_token_from_header(authorization: str = Header(None)) -> str:
    if not authorization:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authorization header missing",
        )
    parts = authorization.split()
    if len(parts) != 2 or parts[0].lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authorization header format. Expected 'Bearer <token>'",
        )
    return parts[1]


@auth_router.post("/signup", status_code=status.HTTP_201_CREATED)
def signup(user_in: UserSignup, controller: AuthController = Depends(lambda: auth_controller)):
    return controller.signup(user_in)


@auth_router.post("/register", status_code=status.HTTP_201_CREATED, include_in_schema=False)
def register(user_in: UserSignup, controller: AuthController = Depends(lambda: auth_controller)):
    return controller.signup(user_in)


@auth_router.post("/login")
def login(login_data: UserLogin, controller: AuthController = Depends(lambda: auth_controller)):
    return controller.login(login_data)


@auth_router.post(
    "/forgot-password",
    response_model=MessageResponse,
    dependencies=[
        Depends(
            rate_limiter(
                max_requests=3,
                window_seconds=60,
                key_prefix="otp_request",
            )
        )
    ],
)
def forgot_password(
    forgot_data: ForgotPasswordRequest,
    controller: AuthController = Depends(lambda: auth_controller),
):
    return controller.forgot_password(forgot_data)


@auth_router.post("/verify-otp", response_model=MessageResponse)
def verify_otp(
    verify_data: VerifyOtpRequest,
    controller: AuthController = Depends(lambda: auth_controller),
):
    return controller.verify_otp(verify_data)


@auth_router.post("/reset-password", response_model=MessageResponse)
def reset_password(
    reset_data: ResetPasswordRequest,
    controller: AuthController = Depends(lambda: auth_controller),
):
    return controller.reset_password(reset_data)


@auth_router.post("/google")
def google_authentication(
    google_data: GoogleAuthRequest,
    controller: AuthController = Depends(lambda: auth_controller),
):
    return controller.google_authentication(google_data)


@auth_router.get("/me")
def get_me(
    token: str = Depends(get_token_from_header),
    controller: AuthController = Depends(lambda: auth_controller),
):
    return controller.get_current_user(token)
