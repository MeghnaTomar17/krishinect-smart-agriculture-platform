"""Authentication, session management, and account recovery endpoints."""

import logging
import secrets
from datetime import datetime, timezone
from urllib.parse import quote
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, HTTPException, Request, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.dependencies import CurrentSession, CurrentUser, DbSession
from app.core.security import hash_opaque_token
from app.schemas.auth import (
    BuyerRegisterRequest,
    EmailRequest,
    FarmerRegisterRequest,
    LoginRequest,
    PasswordChangeRequest,
    PasswordResetRequest,
    SessionRead,
    TokenRequest,
    TokenResponse,
)
from app.services.auth_rate_limiter import enforce_rate_limit
from app.services.auth_service import IssuedSession, auth_service
from app.services.email_delivery import EmailDeliveryUnavailable, OutgoingEmail, get_email_sender

logger = logging.getLogger(__name__)
router = APIRouter()


def _cookie_names() -> tuple[str, str]:
    if get_settings().AUTH_COOKIE_SECURE:
        return "__Host-krishinect_refresh", "__Host-krishinect_csrf"
    return "krishinect_refresh", "krishinect_csrf"


def _set_session_cookies(response: Response, issued: IssuedSession) -> None:
    settings = get_settings()
    refresh_name, csrf_name = _cookie_names()
    max_age = max(0, int((issued.expires_at - datetime.now(timezone.utc)).total_seconds()))
    refresh_path = "/" if settings.AUTH_COOKIE_SECURE else f"{settings.API_V1_PREFIX}/auth"
    attributes = {
        "max_age": max_age,
        "secure": settings.AUTH_COOKIE_SECURE,
        "samesite": "lax",
    }
    response.set_cookie(refresh_name, issued.refresh_token, httponly=True, path=refresh_path, **attributes)
    response.set_cookie(csrf_name, issued.csrf_token, httponly=False, path="/", **attributes)


def _clear_session_cookies(response: Response) -> None:
    settings = get_settings()
    refresh_name, csrf_name = _cookie_names()
    refresh_path = "/" if settings.AUTH_COOKIE_SECURE else f"{settings.API_V1_PREFIX}/auth"
    response.delete_cookie(refresh_name, path=refresh_path, secure=settings.AUTH_COOKIE_SECURE, httponly=True, samesite="lax")
    response.delete_cookie(csrf_name, path="/", secure=settings.AUTH_COOKIE_SECURE, httponly=False, samesite="lax")


def _csrf_from_request(request: Request) -> str:
    _, csrf_name = _cookie_names()
    cookie_value = request.cookies.get(csrf_name, "")
    header_value = request.headers.get("X-CSRF-Token", "")
    if not cookie_value or not header_value or not secrets.compare_digest(cookie_value, header_value):
        raise HTTPException(status_code=403, detail="CSRF validation failed")
    return cookie_value


def _client_address(request: Request) -> str:
    return request.client.host if request.client else "unknown"


async def _rate_limit(
    db: AsyncSession,
    request: Request,
    *,
    scope: str,
    identity: str,
    limit: int,
    window_seconds: int,
) -> None:
    await enforce_rate_limit(
        db,
        scope=scope,
        identity=f"{_client_address(request)}:{identity}",
        limit=limit,
        window_seconds=window_seconds,
    )


def _email_sender():
    try:
        return get_email_sender()
    except EmailDeliveryUnavailable as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Email delivery is not configured",
        ) from exc


async def _send_account_link(sender, message: OutgoingEmail) -> None:
    try:
        await sender.send(message)
    except Exception as exc:
        # Email addresses and action tokens are intentionally excluded from logs.
        logger.error("Account email delivery failed (type=%s)", type(exc).__name__)


def _account_link(kind: str, token: str) -> str:
    base_url = get_settings().FRONTEND_BASE_URL.rstrip("/")
    # Fragments are not sent in the initial HTTP request or Referer header.
    return f"{base_url}/{kind}#token={quote(token, safe='')}"


@router.post("/register/farmer", status_code=status.HTTP_202_ACCEPTED)
async def register_farmer(
    payload: FarmerRegisterRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    db: DbSession,
) -> dict[str, str]:
    await _rate_limit(
        db, request, scope="register_ip", identity="shared", limit=60, window_seconds=3600
    )
    await _rate_limit(
        db, request, scope="register_email", identity=payload.email.lower(), limit=5, window_seconds=3600
    )
    sender = _email_sender()
    user = await auth_service.register_farmer(db, payload)
    if user is not None:
        token = await auth_service.request_email_verification(db, user)
        if token:
            background_tasks.add_task(
                _send_account_link,
                sender,
                OutgoingEmail(
                    recipient=user.email,
                    subject="Verify your KrishiNect email",
                    text=f"Use this single-use link within 24 hours: {_account_link('verify-email', token)}",
                ),
            )
    return {"message": "If registration can proceed, verification instructions will be sent."}


@router.post("/register/buyer", status_code=status.HTTP_202_ACCEPTED)
async def register_buyer(
    payload: BuyerRegisterRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    db: DbSession,
) -> dict[str, str]:
    await _rate_limit(
        db, request, scope="register_ip", identity="shared", limit=60, window_seconds=3600
    )
    await _rate_limit(
        db, request, scope="register_email", identity=payload.email.lower(), limit=5, window_seconds=3600
    )
    sender = _email_sender()
    user = await auth_service.register_buyer(db, payload)
    if user is not None:
        token = await auth_service.request_email_verification(db, user)
        if token:
            background_tasks.add_task(
                _send_account_link,
                sender,
                OutgoingEmail(
                    recipient=user.email,
                    subject="Verify your KrishiNect email",
                    text=f"Use this single-use link within 24 hours: {_account_link('verify-email', token)}",
                ),
            )
    return {"message": "If registration can proceed, verification instructions will be sent."}


@router.post("/login", response_model=TokenResponse)
async def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: DbSession,
) -> TokenResponse:
    await _rate_limit(
        db,
        request,
        scope="login_ip",
        identity="shared",
        limit=100,
        window_seconds=900,
    )
    await _rate_limit(
        db,
        request,
        scope="login",
        identity=payload.email.lower(),
        limit=10,
        window_seconds=900,
    )
    issued = await auth_service.login(db, payload)
    _set_session_cookies(response, issued)
    return issued.response


@router.post("/refresh", response_model=TokenResponse)
async def refresh(
    request: Request,
    response: Response,
    db: DbSession,
) -> TokenResponse:
    refresh_name, _ = _cookie_names()
    refresh_token = request.cookies.get(refresh_name)
    if not refresh_token:
        raise HTTPException(status_code=401, detail="Could not validate credentials")
    await _rate_limit(
        db,
        request,
        scope="refresh_ip",
        identity="shared",
        limit=100,
        window_seconds=900,
    )
    await _rate_limit(
        db,
        request,
        scope="refresh",
        identity=hash_opaque_token(refresh_token),
        limit=30,
        window_seconds=900,
    )
    csrf_token = _csrf_from_request(request)
    issued = await auth_service.refresh(
        db,
        refresh_token=refresh_token,
        csrf_token=csrf_token,
    )
    _set_session_cookies(response, issued)
    return issued.response


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    request: Request,
    response: Response,
    db: DbSession,
) -> Response:
    _csrf_from_request(request)
    refresh_name, _ = _cookie_names()
    refresh_token = request.cookies.get(refresh_name)
    if refresh_token:
        await auth_service.logout_by_refresh_token(db, refresh_token)
    _clear_session_cookies(response)
    response.status_code = status.HTTP_204_NO_CONTENT
    return response


@router.post("/logout-all", status_code=status.HTTP_204_NO_CONTENT)
async def logout_all(
    response: Response,
    user: CurrentUser,
    db: DbSession,
) -> Response:
    await auth_service.logout_all(db, user)
    _clear_session_cookies(response)
    response.status_code = status.HTTP_204_NO_CONTENT
    return response


@router.get("/sessions", response_model=list[SessionRead])
async def list_sessions(
    session: CurrentSession,
    user: CurrentUser,
    db: DbSession,
) -> list[SessionRead]:
    return await auth_service.list_sessions(db, user, session.id)


@router.delete("/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
async def revoke_session(
    session_id: UUID,
    response: Response,
    session: CurrentSession,
    user: CurrentUser,
    db: DbSession,
) -> Response:
    await auth_service.revoke_session(db, user, session_id)
    if session.id == session_id:
        _clear_session_cookies(response)
    response.status_code = status.HTTP_204_NO_CONTENT
    return response


@router.post("/password/change", response_model=TokenResponse)
async def change_password(
    payload: PasswordChangeRequest,
    response: Response,
    user: CurrentUser,
    db: DbSession,
) -> TokenResponse:
    issued = await auth_service.change_password(
        db,
        user,
        current_password=payload.current_password,
        new_password=payload.new_password,
    )
    _set_session_cookies(response, issued)
    return issued.response


@router.post("/password/forgot", status_code=status.HTTP_202_ACCEPTED)
async def forgot_password(
    payload: EmailRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    db: DbSession,
) -> dict[str, str]:
    await _rate_limit(
        db, request, scope="password_reset_ip", identity="shared", limit=30, window_seconds=3600
    )
    await _rate_limit(
        db,
        request,
        scope="password_reset",
        identity=payload.email.lower(),
        limit=5,
        window_seconds=3600,
    )
    sender = _email_sender()
    token = await auth_service.request_password_reset(db, payload.email)
    if token:
        background_tasks.add_task(
            _send_account_link,
            sender,
            OutgoingEmail(
                recipient=payload.email,
                subject="Reset your KrishiNect password",
                text=f"Use this single-use link within 30 minutes: {_account_link('reset-password', token)}",
            ),
        )
    return {"message": "If the account can receive email, password reset instructions will be sent."}


@router.post("/password/reset", status_code=status.HTTP_204_NO_CONTENT)
async def reset_password(request: Request, payload: PasswordResetRequest, db: DbSession) -> Response:
    await _rate_limit(
        db,
        request,
        scope="password_reset_consume",
        identity=hash_opaque_token(payload.token),
        limit=10,
        window_seconds=3600,
    )
    await auth_service.consume_action_token(
        db,
        raw_token=payload.token,
        purpose="password_reset",
        new_password=payload.new_password,
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/email/verification/request", status_code=status.HTTP_202_ACCEPTED)
async def request_email_verification(
    payload: EmailRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    db: DbSession,
) -> dict[str, str]:
    await _rate_limit(
        db, request, scope="email_verification_ip", identity="shared", limit=30, window_seconds=3600
    )
    await _rate_limit(
        db,
        request,
        scope="email_verification",
        identity=payload.email.lower(),
        limit=5,
        window_seconds=3600,
    )
    sender = _email_sender()
    verification = await auth_service.request_email_verification_by_email(db, payload.email)
    if verification:
        user, token = verification
        background_tasks.add_task(
            _send_account_link,
            sender,
            OutgoingEmail(
                recipient=user.email,
                subject="Verify your KrishiNect email",
                text=f"Use this single-use link within 24 hours: {_account_link('verify-email', token)}",
            ),
        )
    return {"message": "If verification is needed, instructions will be sent."}


@router.post("/email/verification/confirm", status_code=status.HTTP_204_NO_CONTENT)
async def confirm_email_verification(request: Request, payload: TokenRequest, db: DbSession) -> Response:
    await _rate_limit(
        db,
        request,
        scope="email_verification_consume",
        identity=hash_opaque_token(payload.token),
        limit=10,
        window_seconds=3600,
    )
    await auth_service.consume_action_token(
        db,
        raw_token=payload.token,
        purpose="email_verification",
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
