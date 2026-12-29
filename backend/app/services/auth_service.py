"""Transactional authentication, session, and account-recovery workflows."""

import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.constants import UserRole
from app.core.security import (
    create_access_token,
    create_opaque_token,
    hash_opaque_token,
    hash_password,
    verify_password,
)
from app.models.auth_session import AuthActionToken, AuthRefreshToken, AuthSession
from app.models.buyer import Buyer
from app.models.farmer import Farmer
from app.models.user import User
from app.schemas.auth import (
    BuyerRegisterRequest,
    FarmerRegisterRequest,
    LoginRequest,
    SessionRead,
    TokenResponse,
)

_INVALID_CREDENTIALS = "Could not validate credentials"
_DUMMY_PASSWORD_HASH = hash_password("nonexistent-account-timing-protection")


@dataclass(frozen=True)
class IssuedSession:
    response: TokenResponse
    refresh_token: str
    csrf_token: str
    expires_at: datetime
    session_id: UUID


class AuthService:
    async def register_farmer(
        self, db: AsyncSession, payload: FarmerRegisterRequest
    ) -> User | None:
        if await self._email_exists(db, payload.email):
            return None
        user = User(
            email=payload.email.lower(),
            hashed_password=hash_password(payload.password),
            role=UserRole.FARMER,
        )
        try:
            db.add(user)
            await db.flush()
            db.add(Farmer(
                user_id=user.id,
                display_name=payload.display_name,
                phone=payload.phone,
                district=payload.district,
                state=payload.state,
            ))
            await db.flush()
            await db.commit()
        except IntegrityError:
            await db.rollback()
            if await self._email_exists(db, payload.email):
                return None
            raise
        return user

    async def register_buyer(
        self, db: AsyncSession, payload: BuyerRegisterRequest
    ) -> User | None:
        if await self._email_exists(db, payload.email):
            return None
        user = User(
            email=payload.email.lower(),
            hashed_password=hash_password(payload.password),
            role=UserRole.BUYER,
        )
        try:
            db.add(user)
            await db.flush()
            db.add(Buyer(
                user_id=user.id,
                display_name=payload.display_name,
                organization=payload.organization,
                phone=payload.phone,
            ))
            await db.flush()
            await db.commit()
        except IntegrityError:
            await db.rollback()
            if await self._email_exists(db, payload.email):
                return None
            raise
        return user

    async def login(self, db: AsyncSession, payload: LoginRequest) -> IssuedSession:
        result = await db.execute(select(User).where(User.email == payload.email.lower()))
        user = result.scalar_one_or_none()
        password_matches = verify_password(
            payload.password,
            user.hashed_password if user is not None and user.hashed_password else _DUMMY_PASSWORD_HASH,
        )
        if user is None or not user.hashed_password or not password_matches:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Incorrect email or password")
        if not user.is_active or user.email_verified_at is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Incorrect email or password")
        issued = await self._create_session(db, user)
        await db.commit()
        return issued

    async def refresh(
        self,
        db: AsyncSession,
        *,
        refresh_token: str,
        csrf_token: str,
    ) -> IssuedSession:
        now = datetime.now(timezone.utc)
        result = await db.execute(
            select(AuthRefreshToken)
            .where(AuthRefreshToken.token_hash == hash_opaque_token(refresh_token))
        )
        token_candidate = result.scalar_one_or_none()
        if token_candidate is None:
            await db.rollback()
            raise HTTPException(status_code=401, detail=_INVALID_CREDENTIALS)

        session_result = await db.execute(
            select(AuthSession).where(AuthSession.id == token_candidate.session_id)
        )
        session_candidate = session_result.scalar_one_or_none()
        if session_candidate is None:
            await db.rollback()
            raise HTTPException(status_code=401, detail=_INVALID_CREDENTIALS)

        # Use a consistent user -> refresh-token -> session lock order shared
        # with password changes/resets to avoid cross-workflow deadlocks.
        user_result = await db.execute(
            select(User).where(User.id == session_candidate.user_id).with_for_update()
        )
        user = user_result.scalar_one_or_none()
        token_result = await db.execute(
            select(AuthRefreshToken)
            .where(AuthRefreshToken.id == token_candidate.id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        old_token = token_result.scalar_one_or_none()
        session_result = await db.execute(
            select(AuthSession)
            .where(AuthSession.id == session_candidate.id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        session = session_result.scalar_one_or_none()
        if old_token is None or session is None:
            await db.rollback()
            raise HTTPException(status_code=401, detail=_INVALID_CREDENTIALS)
        if old_token.used_at is not None:
            if session is not None:
                await db.execute(
                    update(AuthSession)
                    .where(AuthSession.user_id == session.user_id, AuthSession.revoked_at.is_(None))
                    .values(revoked_at=now, revoke_reason="refresh_reuse")
                )
                await db.commit()
            else:
                await db.rollback()
            raise HTTPException(status_code=401, detail=_INVALID_CREDENTIALS)

        if (
            session is None
            or old_token.revoked_at is not None
            or session.revoked_at is not None
            or old_token.expires_at <= now
            or session.expires_at <= now
        ):
            await db.rollback()
            raise HTTPException(status_code=401, detail=_INVALID_CREDENTIALS)
        if not secrets.compare_digest(hash_opaque_token(csrf_token), session.csrf_token_hash):
            await db.rollback()
            raise HTTPException(status_code=403, detail="CSRF validation failed")

        if user is None or not user.is_active:
            if user is not None:
                await self._revoke_user_sessions(db, user.id, now, "account_inactive")
            else:
                session.revoked_at = now
                session.revoke_reason = "account_inactive"
            await db.commit()
            raise HTTPException(status_code=401, detail=_INVALID_CREDENTIALS)

        refresh_value = create_opaque_token()
        csrf_value = create_opaque_token()
        new_token = AuthRefreshToken(
            session_id=session.id,
            token_hash=hash_opaque_token(refresh_value),
            expires_at=session.expires_at,
        )
        db.add(new_token)
        await db.flush()
        old_token.used_at = now
        old_token.replaced_by_id = new_token.id
        session.csrf_token_hash = hash_opaque_token(csrf_value)
        session.last_used_at = now
        issued = self._issued(user, session, refresh_value, csrf_value)
        await db.commit()
        return issued

    async def logout(self, db: AsyncSession, session: AuthSession) -> None:
        if session.revoked_at is None:
            session.revoked_at = datetime.now(timezone.utc)
            session.revoke_reason = "logout"
            await db.execute(
                update(AuthRefreshToken)
                .where(AuthRefreshToken.session_id == session.id, AuthRefreshToken.revoked_at.is_(None))
                .values(revoked_at=session.revoked_at)
            )
            await db.commit()

    async def logout_by_refresh_token(self, db: AsyncSession, raw_token: str) -> None:
        result = await db.execute(
            select(AuthRefreshToken).where(
                AuthRefreshToken.token_hash == hash_opaque_token(raw_token)
            )
        )
        token = result.scalar_one_or_none()
        if token is None:
            await db.rollback()
            return
        session_result = await db.execute(select(AuthSession).where(AuthSession.id == token.session_id))
        session_candidate = session_result.scalar_one_or_none()
        if session_candidate is None:
            await db.rollback()
            return
        await db.execute(select(User).where(User.id == session_candidate.user_id).with_for_update())
        session_result = await db.execute(
            select(AuthSession).where(AuthSession.id == session_candidate.id).with_for_update()
        )
        session = session_result.scalar_one_or_none()
        if session is not None and session.revoked_at is None:
            now = datetime.now(timezone.utc)
            session.revoked_at = now
            session.revoke_reason = "logout"
            await db.execute(
                update(AuthRefreshToken)
                .where(AuthRefreshToken.session_id == session.id, AuthRefreshToken.revoked_at.is_(None))
                .values(revoked_at=now)
            )
            await db.commit()

    async def logout_all(self, db: AsyncSession, user: User) -> None:
        now = datetime.now(timezone.utc)
        await db.execute(
            update(AuthSession)
            .where(AuthSession.user_id == user.id, AuthSession.revoked_at.is_(None))
            .values(revoked_at=now, revoke_reason="logout_all")
        )
        await db.execute(
            update(AuthRefreshToken)
            .where(
                AuthRefreshToken.session_id.in_(
                    select(AuthSession.id).where(AuthSession.user_id == user.id)
                ),
                AuthRefreshToken.revoked_at.is_(None),
            )
            .values(revoked_at=now)
        )
        await db.commit()

    async def list_sessions(
        self, db: AsyncSession, user: User, current_session_id: UUID
    ) -> list[SessionRead]:
        result = await db.execute(
            select(AuthSession)
            .where(
                AuthSession.user_id == user.id,
                AuthSession.revoked_at.is_(None),
                AuthSession.expires_at > datetime.now(timezone.utc),
            )
            .order_by(AuthSession.created_at.desc())
        )
        return [
            SessionRead(
                id=session.id,
                created_at=session.created_at,
                last_used_at=session.last_used_at,
                expires_at=session.expires_at,
                is_current=session.id == current_session_id,
            )
            for session in result.scalars().all()
        ]

    async def revoke_session(self, db: AsyncSession, user: User, session_id: UUID) -> None:
        result = await db.execute(
            select(AuthSession).where(
                AuthSession.id == session_id,
                AuthSession.user_id == user.id,
                AuthSession.revoked_at.is_(None),
            ).with_for_update()
        )
        session = result.scalar_one_or_none()
        if session is not None:
            now = datetime.now(timezone.utc)
            session.revoked_at = now
            session.revoke_reason = "user_revoked"
            await db.execute(
                update(AuthRefreshToken)
                .where(AuthRefreshToken.session_id == session.id, AuthRefreshToken.revoked_at.is_(None))
                .values(revoked_at=now)
            )
            await db.commit()

    async def change_password(
        self,
        db: AsyncSession,
        user: User,
        *,
        current_password: str,
        new_password: str,
    ) -> IssuedSession:
        result = await db.execute(select(User).where(User.id == user.id).with_for_update())
        locked_user = result.scalar_one()
        if not locked_user.hashed_password or not verify_password(current_password, locked_user.hashed_password):
            raise HTTPException(status_code=400, detail="Current password is incorrect")
        locked_user.hashed_password = hash_password(new_password)
        now = datetime.now(timezone.utc)
        await self._revoke_user_sessions(db, locked_user.id, now, "password_changed")
        issued = await self._create_session(db, locked_user)
        await db.commit()
        return issued

    async def request_password_reset(self, db: AsyncSession, email: str) -> str | None:
        result = await db.execute(select(User).where(User.email == email.lower()))
        user = result.scalar_one_or_none()
        if user is None or not user.is_active or not user.hashed_password:
            return None
        return await self._create_action_token(db, user, "password_reset", timedelta(minutes=30))

    async def request_email_verification(self, db: AsyncSession, user: User) -> str | None:
        if user.email_verified_at is not None:
            return None
        return await self._create_action_token(db, user, "email_verification", timedelta(hours=24))

    async def request_email_verification_by_email(self, db: AsyncSession, email: str) -> tuple[User, str] | None:
        result = await db.execute(select(User).where(User.email == email.lower()))
        user = result.scalar_one_or_none()
        if user is None or not user.is_active or user.email_verified_at is not None:
            return None
        token = await self._create_action_token(db, user, "email_verification", timedelta(hours=24))
        return user, token

    async def consume_action_token(
        self,
        db: AsyncSession,
        *,
        raw_token: str,
        purpose: str,
        new_password: str | None = None,
    ) -> User:
        now = datetime.now(timezone.utc)
        result = await db.execute(
            select(AuthActionToken)
            .where(
                AuthActionToken.token_hash == hash_opaque_token(raw_token),
                AuthActionToken.purpose == purpose,
            )
            .with_for_update()
        )
        action = result.scalar_one_or_none()
        if action is None or action.used_at is not None or action.expires_at <= now:
            await db.rollback()
            raise HTTPException(status_code=400, detail="This link is invalid or expired")
        user_result = await db.execute(select(User).where(User.id == action.user_id).with_for_update())
        user = user_result.scalar_one_or_none()
        if user is None or not user.is_active:
            action.used_at = now
            await db.commit()
            raise HTTPException(status_code=400, detail="This link is invalid or expired")

        action.used_at = now
        if purpose == "password_reset":
            if not user.hashed_password:
                await db.commit()
                raise HTTPException(status_code=400, detail="This link is invalid or expired")
            if new_password is None:
                raise ValueError("Password reset requires a new password")
            user.hashed_password = hash_password(new_password)
            await self._revoke_user_sessions(db, user.id, now, "password_reset")
            await db.execute(
                update(AuthActionToken)
                .where(
                    AuthActionToken.user_id == user.id,
                    AuthActionToken.purpose == "password_reset",
                    AuthActionToken.id != action.id,
                    AuthActionToken.used_at.is_(None),
                )
                .values(used_at=now)
            )
        else:
            user.email_verified_at = now
        await db.commit()
        return user

    async def _create_action_token(
        self, db: AsyncSession, user: User, purpose: str, ttl: timedelta
    ) -> str:
        now = datetime.now(timezone.utc)
        await db.execute(
            update(AuthActionToken)
            .where(
                AuthActionToken.user_id == user.id,
                AuthActionToken.purpose == purpose,
                AuthActionToken.used_at.is_(None),
            )
            .values(used_at=now)
        )
        raw_token = create_opaque_token()
        db.add(AuthActionToken(
            user_id=user.id,
            purpose=purpose,
            token_hash=hash_opaque_token(raw_token),
            expires_at=now + ttl,
        ))
        await db.commit()
        return raw_token

    async def _create_session(self, db: AsyncSession, user: User) -> IssuedSession:
        settings = get_settings()
        now = datetime.now(timezone.utc)
        expires_at = now + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
        refresh_value = create_opaque_token()
        csrf_value = create_opaque_token()
        session = AuthSession(
            user_id=user.id,
            expires_at=expires_at,
            last_used_at=now,
            csrf_token_hash=hash_opaque_token(csrf_value),
        )
        db.add(session)
        await db.flush()
        db.add(AuthRefreshToken(
            session_id=session.id,
            token_hash=hash_opaque_token(refresh_value),
            expires_at=expires_at,
        ))
        await db.flush()
        return self._issued(user, session, refresh_value, csrf_value)

    async def issue_google_session(self, db: AsyncSession, user: User) -> IssuedSession:
        """Issue normal platform session within the caller's verified OIDC transaction."""
        if not user.is_active or user.email_verified_at is None or user.role not in (UserRole.FARMER, UserRole.BUYER):
            raise HTTPException(status_code=401, detail=_INVALID_CREDENTIALS)
        return await self._create_session(db, user)

    def _issued(
        self, user: User, session: AuthSession, refresh_value: str, csrf_value: str
    ) -> IssuedSession:
        access_expiry = timedelta(minutes=get_settings().ACCESS_TOKEN_EXPIRE_MINUTES)
        token = create_access_token(
            subject=str(user.id),
            role=user.role.value,
            session_id=str(session.id),
            expires_delta=access_expiry,
        )
        return IssuedSession(
            response=TokenResponse(access_token=token, role=user.role),
            refresh_token=refresh_value,
            csrf_token=csrf_value,
            expires_at=session.expires_at,
            session_id=session.id,
        )

    async def _revoke_user_sessions(
        self, db: AsyncSession, user_id: UUID, now: datetime, reason: str
    ) -> None:
        await db.execute(
            update(AuthSession)
            .where(AuthSession.user_id == user_id, AuthSession.revoked_at.is_(None))
            .values(revoked_at=now, revoke_reason=reason)
        )
        await db.execute(
            update(AuthRefreshToken)
            .where(
                AuthRefreshToken.session_id.in_(
                    select(AuthSession.id).where(AuthSession.user_id == user_id)
                ),
                AuthRefreshToken.revoked_at.is_(None),
            )
            .values(revoked_at=now)
        )

    async def _email_exists(self, db: AsyncSession, email: str) -> bool:
        result = await db.execute(select(User.id).where(User.email == email.lower()))
        return result.scalar_one_or_none() is not None


auth_service = AuthService()
