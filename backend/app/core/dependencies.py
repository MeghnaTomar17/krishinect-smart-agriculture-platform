"""
KrishiNect - core/dependencies.py

Purpose:
    FastAPI dependency injection callables for DB sessions, current user, and RBAC.

Responsibilities:
    - Provide async DB session per request
    - Resolve authenticated user from JWT
    - Enforce farmer/buyer/admin role requirements

Future Dependencies:
    - All protected routers
    - security.py for token parsing

TODOs:
    - Implement get_db, get_current_user, require_role("farmer"|"buyer")
"""

from typing import Annotated, AsyncGenerator, Optional

from fastapi import Depends, HTTPException, status

# TODO: from sqlalchemy.ext.asyncio import AsyncSession
# TODO: from app.database.session import async_session_maker


async def get_db() -> AsyncGenerator[None, None]:
    """Yield database session. TODO: implement with async_session_maker."""
    # Placeholder – no session yet
    yield None


async def get_current_user_id(
    # token: str = Depends(oauth2_scheme),
) -> Optional[str]:
    """Extract user ID from JWT. TODO: implement."""
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Authentication not yet implemented",
    )


def require_farmer(
    user_id: Annotated[str, Depends(get_current_user_id)],
) -> str:
    """Ensure current user has farmer role. TODO: check role claim."""
    _ = user_id
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="RBAC not yet implemented",
    )


def require_buyer(
    user_id: Annotated[str, Depends(get_current_user_id)],
) -> str:
    """Ensure current user has buyer role. TODO: check role claim."""
    _ = user_id
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="RBAC not yet implemented",
    )
