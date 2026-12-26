"""FastAPI dependency injection for DB sessions, auth, and RBAC."""

import uuid
from collections.abc import AsyncGenerator
from datetime import datetime, timezone
from typing import Annotated, Callable

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.constants import UserRole
from app.core.security import decode_access_token
from app.database.session import get_async_session
from app.models.auth_session import AuthSession
from app.models.user import User

settings = get_settings()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl=f"{settings.API_V1_PREFIX}/auth/login")
optional_oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl=f"{settings.API_V1_PREFIX}/auth/login",
    auto_error=False,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async for session in get_async_session():
        yield session


DbSession = Annotated[AsyncSession, Depends(get_db)]


async def get_current_session(
    token: Annotated[str, Depends(oauth2_scheme)],
    db: DbSession,
) -> AuthSession:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = decode_access_token(token)
        user_id = payload.get("sub")
        if user_id is None:
            raise credentials_exception
        user_uuid = uuid.UUID(str(user_id))
        session_uuid = uuid.UUID(str(payload.get("sid")))
        role = UserRole(payload.get("role"))
    except (ValueError, TypeError):
        raise credentials_exception from None

    session_result = await db.execute(
        select(AuthSession).where(
            AuthSession.id == session_uuid,
            AuthSession.user_id == user_uuid,
            AuthSession.revoked_at.is_(None),
            AuthSession.expires_at > datetime.now(timezone.utc),
        )
    )
    auth_session = session_result.scalar_one_or_none()
    user_result = await db.execute(select(User).where(User.id == user_uuid))
    user = user_result.scalar_one_or_none()
    if auth_session is None or user is None or user.role != role:
        raise credentials_exception
    if not user.is_active:
        await db.execute(
            update(AuthSession)
            .where(AuthSession.user_id == user_uuid, AuthSession.revoked_at.is_(None))
            .values(revoked_at=datetime.now(timezone.utc), revoke_reason="account_inactive")
        )
        await db.commit()
        raise credentials_exception
    return auth_session


CurrentSession = Annotated[AuthSession, Depends(get_current_session)]


async def get_current_user(
    session: CurrentSession,
    db: DbSession,
) -> User:
    result = await db.execute(select(User).where(User.id == session.user_id))
    user = result.scalar_one_or_none()
    if user is None or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Could not validate credentials")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


async def get_optional_current_user(
    token: Annotated[str | None, Depends(optional_oauth2_scheme)],
    db: DbSession,
) -> User | None:
    """Resolve an optional bearer token while rejecting invalid supplied tokens."""
    if token is None:
        return None
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = decode_access_token(token)
        user_id = payload.get("sub")
        if user_id is None:
            raise credentials_exception
        user_uuid = uuid.UUID(str(user_id))
    except (ValueError, TypeError):
        raise credentials_exception from None

    result = await db.execute(select(User).where(User.id == user_uuid))
    user = result.scalar_one_or_none()
    if user is None or not user.is_active:
        raise credentials_exception
    return user


OptionalCurrentUser = Annotated[User | None, Depends(get_optional_current_user)]


def require_role(required_role: UserRole) -> Callable[[User], User]:
    def dependency(user: CurrentUser) -> User:
        if user.role != required_role:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Requires {required_role.value} role",
            )
        return user

    return dependency


RequireFarmer = Annotated[User, Depends(require_role(UserRole.FARMER))]
RequireBuyer = Annotated[User, Depends(require_role(UserRole.BUYER))]
RequireAdmin = Annotated[User, Depends(require_role(UserRole.ADMIN))]
