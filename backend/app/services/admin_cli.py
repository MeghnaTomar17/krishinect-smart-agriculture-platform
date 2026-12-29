"""Operator command that grants the administrator role. There is no HTTP path to it.

``python -m app.services.admin_cli promote --email person@example.com``
"""

import argparse
import asyncio
from datetime import datetime, timezone

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import UserRole
from app.database.session import get_session_maker
from app.models.auth_session import AuthSession
from app.models.user import User


async def promote(db: AsyncSession, email: str) -> None:
    """Promote an existing, verified, active account and end its current sessions."""

    user = (await db.execute(select(User).where(User.email == email.strip().lower()))).scalar_one_or_none()
    if user is None or not user.is_active or user.email_verified_at is None or not user.hashed_password:
        raise ValueError("An existing, active and verified account is required")
    user.role = UserRole.ADMIN
    await db.execute(
        update(AuthSession)
        .where(AuthSession.user_id == user.id, AuthSession.revoked_at.is_(None))
        .values(revoked_at=datetime.now(timezone.utc), revoke_reason="logout_all")
    )
    await db.commit()


async def _run(email: str) -> None:
    async with get_session_maker()() as session:
        await promote(session, email)
    print("Administrator role granted. The account must sign in again.")


def main() -> None:
    parser = argparse.ArgumentParser(description="KrishiNect administrator operations")
    parser.add_argument("action", choices=["promote"])
    parser.add_argument("--email", required=True)
    try:
        asyncio.run(_run(parser.parse_args().email))
    except ValueError as error:
        raise SystemExit(str(error))


if __name__ == "__main__":
    main()
