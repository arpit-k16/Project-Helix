from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Request, status
from fastapi.security import OAuth2PasswordRequestForm

from app.core.rate_limit import RateLimitRule, rate_limit
from app.dependencies.auth import get_current_active_user
from app.dependencies.services import get_auth_service
from app.models.user import User
from app.schemas.auth import (
    ChangePasswordRequest,
    ForgotPasswordRequest,
    LoginRequest,
    MessageResponse,
    RefreshTokenRequest,
    RegisterRequest,
    ResetPasswordRequest,
    TokenResponse,
    UserResponse,
)
from app.services.auth import AuthService

router = APIRouter()


def client_ip(request: Request) -> str | None:
    forwarded_for = request.headers.get("x-forwarded-for")
    if forwarded_for:
        return forwarded_for.split(",")[0].strip()
    return request.client.host if request.client else None


def user_agent(request: Request) -> str | None:
    return request.headers.get("user-agent")


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register(
    payload: RegisterRequest,
    request: Request,
    _: Annotated[None, Depends(rate_limit(RateLimitRule(limit=10, window_seconds=300)))],
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
) -> TokenResponse:
    return await auth_service.register(
        email=payload.email,
        password=payload.password,
        first_name=payload.first_name,
        last_name=payload.last_name,
        workspace_name=payload.workspace_name,
        workspace_slug=payload.workspace_slug,
        ip_address=client_ip(request),
        user_agent=user_agent(request),
    )


@router.post("/login", response_model=TokenResponse)
async def login(
    payload: LoginRequest,
    request: Request,
    _: Annotated[None, Depends(rate_limit(RateLimitRule(limit=10, window_seconds=300)))],
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
) -> TokenResponse:
    return await auth_service.login(
        email=payload.email,
        password=payload.password,
        workspace_slug=payload.workspace_slug,
        ip_address=client_ip(request),
        user_agent=user_agent(request),
    )


@router.post("/token", response_model=TokenResponse)
async def token(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    request: Request,
    _: Annotated[None, Depends(rate_limit(RateLimitRule(limit=10, window_seconds=300)))],
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
) -> TokenResponse:
    return await auth_service.login(
        email=form_data.username,
        password=form_data.password,
        ip_address=client_ip(request),
        user_agent=user_agent(request),
    )


@router.post("/refresh", response_model=TokenResponse)
async def refresh(
    payload: RefreshTokenRequest,
    request: Request,
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
) -> TokenResponse:
    return await auth_service.refresh(
        refresh_token=payload.refresh_token,
        ip_address=client_ip(request),
        user_agent=user_agent(request),
    )


@router.post("/logout", response_model=MessageResponse)
async def logout(
    payload: RefreshTokenRequest,
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
) -> MessageResponse:
    return await auth_service.logout(refresh_token=payload.refresh_token)


@router.get("/me", response_model=UserResponse)
async def me(current_user: Annotated[User, Depends(get_current_active_user)]) -> User:
    return current_user


@router.post("/change-password", response_model=MessageResponse)
async def change_password(
    payload: ChangePasswordRequest,
    current_user: Annotated[User, Depends(get_current_active_user)],
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
) -> MessageResponse:
    return await auth_service.change_password(
        user=current_user,
        current_password=payload.current_password,
        new_password=payload.new_password,
    )


@router.post("/forgot-password", response_model=MessageResponse)
async def forgot_password(
    payload: ForgotPasswordRequest,
    request: Request,
    _: Annotated[None, Depends(rate_limit(RateLimitRule(limit=5, window_seconds=900)))],
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
) -> MessageResponse:
    return await auth_service.forgot_password(
        email=payload.email,
        ip_address=client_ip(request),
        user_agent=user_agent(request),
    )


@router.post("/reset-password", response_model=MessageResponse)
async def reset_password(
    payload: ResetPasswordRequest,
    _: Annotated[None, Depends(rate_limit(RateLimitRule(limit=5, window_seconds=900)))],
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
) -> MessageResponse:
    return await auth_service.reset_password(token=payload.token, new_password=payload.new_password)
