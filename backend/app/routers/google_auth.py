"""Google OIDC entry points; provider credentials never become platform bearer tokens."""

import secrets
from datetime import datetime, timedelta, timezone
from typing import Literal

from fastapi import APIRouter, HTTPException, Request, Response
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.constants import UserRole
from app.core.dependencies import CurrentSession, CurrentUser, DbSession, OptionalCurrentUser
from app.core.security import create_opaque_token, hash_opaque_token, verify_password
from app.models.auth_session import AuthRefreshToken, AuthSession
from app.models.buyer import Buyer
from app.models.farmer import Farmer
from app.models.google_auth import GoogleAuthFlow, GoogleIdentity, GoogleOnboarding
from app.models.user import User
from app.routers.auth import _cookie_names, _rate_limit, _set_session_cookies
from app.schemas.auth import TokenResponse
from app.services.auth_service import auth_service
from app.services.google_oidc import GoogleOIDCError, authorization_url, exchange_code

router = APIRouter()
_TTL = timedelta(minutes=10)
_ROLES = (UserRole.FARMER, UserRole.BUYER)


class GoogleOnboardingRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    role: Literal["farmer", "buyer"]
    display_name: str = Field(min_length=1, max_length=255)
    phone: str | None = Field(default=None, max_length=32)
    district: str | None = Field(default=None, max_length=128)
    state: str | None = Field(default=None, max_length=128)
    organization: str | None = Field(default=None, max_length=255)


class GoogleLinkRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    current_password: str = Field(min_length=8, max_length=128)


def _require_enabled():
    settings = get_settings()
    if not settings.GOOGLE_OAUTH_ENABLED:
        raise HTTPException(status_code=503, detail="Google sign-in is unavailable")
    return settings


def _require_origin(request: Request) -> None:
    """Every cookie-authorized mutation requires the exact configured browser origin."""
    if request.headers.get("origin") != get_settings().FRONTEND_BASE_URL.rstrip("/"):
        raise HTTPException(status_code=403, detail="CSRF validation failed")


def _cookie(kind: Literal["flow", "onboarding"]) -> tuple[str, str, bool]:
    settings = get_settings()
    secure = settings.AUTH_COOKIE_SECURE
    prefix = "__Host-" if secure else ""
    return f"{prefix}krishinect_google_{kind}", "/" if secure else f"{settings.API_V1_PREFIX}/auth/google", secure


def _set_flow_cookie(response: Response, kind: Literal["flow", "onboarding"], token: str) -> None:
    name, path, secure = _cookie(kind)
    response.set_cookie(name, token, path=path, secure=secure, httponly=True, samesite="lax", max_age=int(_TTL.total_seconds()))


def _clear_flow_cookie(response: Response, kind: Literal["flow", "onboarding"]) -> None:
    name, path, secure = _cookie(kind)
    response.delete_cookie(name, path=path, secure=secure, httponly=True, samesite="lax")


def _result(status: Literal["success", "onboarding", "collision", "error", "linked"]) -> RedirectResponse:
    return RedirectResponse(f"{get_settings().FRONTEND_BASE_URL.rstrip('/')}/google-auth?status={status}", status_code=303,
                            headers={"Cache-Control": "no-store", "Referrer-Policy": "no-referrer"})


@router.get("/status")
async def google_status(user: OptionalCurrentUser, db: DbSession) -> dict[str, bool]:
    result = {"enabled": get_settings().GOOGLE_OAUTH_ENABLED}
    if user is not None:
        result["has_password"] = bool(user.hashed_password)
        result["linked"] = result["enabled"] and (await db.execute(select(GoogleIdentity).where(GoogleIdentity.user_id == user.id))).scalar_one_or_none() is not None
    return result


async def _start(request: Request, response: Response, db: AsyncSession, user: User | None = None, session: AuthSession | None = None) -> dict[str, str]:
    settings = _require_enabled()
    _require_origin(request)
    await _rate_limit(db, request, scope="google_start", identity="shared", limit=30, window_seconds=900)
    now = datetime.now(timezone.utc)
    state, browser, nonce, verifier = (create_opaque_token() for _ in range(4))
    await db.execute(delete(GoogleAuthFlow).where(GoogleAuthFlow.expires_at <= now))
    await db.execute(delete(GoogleOnboarding).where(GoogleOnboarding.expires_at <= now))
    db.add(GoogleAuthFlow(state_hash=hash_opaque_token(state), browser_hash=hash_opaque_token(browser),
                          nonce_hash=hash_opaque_token(nonce), verifier=verifier, expires_at=now + _TTL,
                          user_id=user.id if user is not None else None, session_id=session.id if session is not None else None))
    await db.commit()
    _set_flow_cookie(response, "flow", browser)
    _clear_flow_cookie(response, "onboarding")
    return {"authorization_url": authorization_url(settings, state=state, nonce=nonce, verifier=verifier)}


@router.post("/start")
async def start(request: Request, response: Response, db: DbSession) -> dict[str, str]:
    return await _start(request, response, db)


@router.post("/link/start")
async def link_start(payload: GoogleLinkRequest, request: Request, response: Response, user: CurrentUser, session: CurrentSession, db: DbSession) -> dict[str, str]:
    _require_enabled()
    _require_origin(request)
    await _rate_limit(db, request, scope="google_link_password", identity=str(user.id), limit=5, window_seconds=900)
    if (user.role not in _ROLES or not user.is_active or user.email_verified_at is None or not user.hashed_password
        or not verify_password(payload.current_password, user.hashed_password)):
        raise HTTPException(status_code=403, detail="Google linking is unavailable or current password is incorrect")
    if (await db.execute(select(GoogleIdentity).where(GoogleIdentity.user_id == user.id))).scalar_one_or_none() is not None:
        raise HTTPException(status_code=409, detail="Google is already linked")
    return await _start(request, response, db, user, session)


async def _consume_flow(request: Request, db: AsyncSession) -> tuple[str, str, object, object] | None:
    states = request.query_params.getlist("state")
    browser = request.cookies.get(_cookie("flow")[0], "")
    if len(states) != 1 or not (32 <= len(states[0]) <= 128 and 32 <= len(browser) <= 128):
        return None
    flow = (await db.execute(select(GoogleAuthFlow).where(GoogleAuthFlow.state_hash == hash_opaque_token(states[0])).with_for_update())).scalar_one_or_none()
    now = datetime.now(timezone.utc)
    if (flow is None or flow.used_at is not None or flow.expires_at <= now or not flow.verifier
        or not secrets.compare_digest(flow.browser_hash, hash_opaque_token(browser))):
        await db.rollback()
        return None
    captured = (flow.verifier, flow.nonce_hash, flow.user_id, flow.session_id)
    flow.used_at = now
    flow.verifier = None
    await db.commit()  # Consume before the outbound exchange; replay never re-exchanges the code.
    return captured


async def _linked_user(request: Request, db: AsyncSession, user_id, session_id) -> User | None:
    """Recheck the exact current browser session, including revocation, after provider exchange."""
    user = (await db.execute(select(User).where(User.id == user_id).with_for_update())).scalar_one_or_none()
    refresh = request.cookies.get(_cookie_names()[0], "")
    if not refresh or user is None or user.role not in _ROLES or not user.is_active or not user.hashed_password or user.email_verified_at is None:
        return None
    now = datetime.now(timezone.utc)
    # Match the existing refresh/session revocation lock order: user, session, token.
    session = (await db.execute(select(AuthSession).where(AuthSession.id == session_id, AuthSession.user_id == user_id).with_for_update())).scalar_one_or_none()
    if session is None or session.revoked_at is not None or session.expires_at <= now:
        return None
    refresh_row = (await db.execute(select(AuthRefreshToken).where(AuthRefreshToken.token_hash == hash_opaque_token(refresh), AuthRefreshToken.session_id == session_id).with_for_update())).scalar_one_or_none()
    if refresh_row is None or refresh_row.used_at is not None or refresh_row.revoked_at is not None or refresh_row.expires_at <= now:
        return None
    return user


@router.get("/callback")
async def callback(request: Request, db: DbSession) -> RedirectResponse:
    if not get_settings().GOOGLE_OAUTH_ENABLED:
        return _result("error")
    await _rate_limit(db, request, scope="google_callback", identity="shared", limit=60, window_seconds=900)
    consumed = await _consume_flow(request, db)
    if consumed is None:
        return _result("error")
    verifier, nonce_hash, user_id, session_id = consumed

    def result(status: Literal["success", "onboarding", "collision", "error", "linked"]):
        response = _result(status)
        _clear_flow_cookie(response, "flow")
        return response

    codes = request.query_params.getlist("code")
    if request.query_params.get("error") or len(codes) != 1:
        return result("error")
    try:
        claims = await exchange_code(get_settings(), code=codes[0], verifier=verifier, nonce_hash=nonce_hash)
    except GoogleOIDCError:
        return result("error")
    try:
        identity = (await db.execute(select(GoogleIdentity).where(GoogleIdentity.subject == claims.subject))).scalar_one_or_none()
        if user_id is not None:
            user = await _linked_user(request, db, user_id, session_id)
            if user is None or user.email != claims.email:
                await db.rollback()
                return result("error")
            if identity is not None:
                await db.rollback()
                return result("linked" if identity.user_id == user.id else "collision")
            if (await db.execute(select(GoogleIdentity).where(GoogleIdentity.user_id == user.id))).scalar_one_or_none() is not None:
                await db.rollback()
                return result("collision")
            db.add(GoogleIdentity(subject=claims.subject, user_id=user.id))
            await db.commit()
            return result("linked")
        if identity is not None:
            user = (await db.execute(select(User).where(User.id == identity.user_id).with_for_update())).scalar_one_or_none()
            if user is None or user.role not in _ROLES or not user.is_active or user.email_verified_at is None or user.email != claims.email:
                await db.rollback()
                return result("error")
            issued = await auth_service.issue_google_session(db, user)
            await db.commit()
            response = result("success")
            _set_session_cookies(response, issued)
            _clear_flow_cookie(response, "onboarding")
            return response
        if (await db.execute(select(User.id).where(User.email == claims.email))).scalar_one_or_none() is not None:
            await db.rollback()
            return result("collision")  # Explicitly never auto-link by email.
        if not claims.authoritative_email:
            await db.rollback()
            return result("error")
        raw = create_opaque_token()
        db.add(GoogleOnboarding(token_hash=hash_opaque_token(raw), subject=claims.subject, email=claims.email,
                                display_name=claims.display_name, expires_at=datetime.now(timezone.utc) + _TTL))
        await db.commit()
        response = result("onboarding")
        _set_flow_cookie(response, "onboarding", raw)
        return response
    except IntegrityError:
        await db.rollback()
        return result("collision")


async def _pending(request: Request, db: AsyncSession, *, lock: bool) -> GoogleOnboarding:
    raw = request.cookies.get(_cookie("onboarding")[0], "")
    if not 32 <= len(raw) <= 128:
        raise HTTPException(status_code=400, detail="Google onboarding expired; start again")
    query = select(GoogleOnboarding).where(GoogleOnboarding.token_hash == hash_opaque_token(raw))
    if lock:
        query = query.with_for_update()
    pending = (await db.execute(query)).scalar_one_or_none()
    if pending is None or pending.used_at is not None or pending.expires_at <= datetime.now(timezone.utc):
        await db.rollback()
        raise HTTPException(status_code=400, detail="Google onboarding expired; start again")
    return pending


@router.get("/onboarding")
async def onboarding_info(request: Request, db: DbSession) -> dict[str, str]:
    _require_enabled()
    await _rate_limit(db, request, scope="google_onboarding_read", identity="shared", limit=60, window_seconds=900)
    pending = await _pending(request, db, lock=False)
    return {"display_name": pending.display_name, "email": pending.email}


@router.post("/onboarding", response_model=TokenResponse)
async def onboarding(payload: GoogleOnboardingRequest, request: Request, response: Response, db: DbSession) -> TokenResponse:
    _require_enabled()
    _require_origin(request)
    await _rate_limit(db, request, scope="google_onboarding_submit", identity="shared", limit=15, window_seconds=900)
    pending = await _pending(request, db, lock=True)
    pending.used_at = datetime.now(timezone.utc)
    # Keep the one-use marker outside a savepoint, even if a concurrent account insert collides.
    try:
        async with db.begin_nested():
            user = User(email=pending.email, role=UserRole(payload.role), hashed_password=None, email_verified_at=pending.used_at)
            db.add(user)
            await db.flush()
            profile = Farmer(user_id=user.id, display_name=payload.display_name, phone=payload.phone, district=payload.district, state=payload.state) if user.role == UserRole.FARMER else Buyer(user_id=user.id, display_name=payload.display_name, phone=payload.phone, organization=payload.organization)
            db.add(profile)
            db.add(GoogleIdentity(subject=pending.subject, user_id=user.id))
            await db.flush()
            issued = await auth_service.issue_google_session(db, user)
    except IntegrityError:
        await db.commit()
        raise HTTPException(status_code=409, detail="Google account or email already registered; sign in to the original account") from None
    await db.commit()
    _clear_flow_cookie(response, "onboarding")
    _set_session_cookies(response, issued)
    return issued.response
