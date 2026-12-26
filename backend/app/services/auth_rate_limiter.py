"""PostgreSQL-backed fixed-window rate limits shared across API workers."""

import hashlib
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException, status
from sqlalchemy import case, delete
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.auth_session import AuthRateLimitBucket


async def enforce_rate_limit(
    db: AsyncSession,
    *,
    scope: str,
    identity: str,
    limit: int,
    window_seconds: int,
) -> None:
    """Atomically increment a hashed identity bucket and reject excess requests."""
    now = datetime.now(timezone.utc)
    window_start = datetime.fromtimestamp(
        int(now.timestamp()) // window_seconds * window_seconds,
        tz=timezone.utc,
    )
    bucket_key = hashlib.sha256(f"{scope}:{identity}".encode("utf-8")).hexdigest()
    table = AuthRateLimitBucket.__table__
    insert_statement = insert(AuthRateLimitBucket).values(
        bucket_key=bucket_key,
        window_started_at=window_start,
        request_count=1,
        updated_at=now,
    )
    statement = insert_statement.on_conflict_do_update(
        index_elements=[table.c.bucket_key],
        set_={
            "window_started_at": window_start,
            "request_count": case(
                (table.c.window_started_at == window_start, table.c.request_count + 1),
                else_=1,
            ),
            "updated_at": now,
        },
    ).returning(table.c.request_count)
    result = await db.execute(statement)
    count = result.scalar_one()
    await db.execute(
        delete(AuthRateLimitBucket).where(
            AuthRateLimitBucket.updated_at < now - timedelta(days=1)
        )
    )
    await db.commit()
    if count > limit:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many requests. Try again later",
            headers={"Retry-After": str(window_seconds)},
        )
