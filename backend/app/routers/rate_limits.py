"""Per-account limits applied after authentication and role checks."""

from app.core.dependencies import DbSession, RequireFarmer
from app.services.auth_rate_limiter import enforce_rate_limit

PREDICTIONS_PER_MINUTE = 20


async def limit_predictions(user: RequireFarmer, db: DbSession) -> None:
    await enforce_rate_limit(
        db, scope="prediction", identity=str(user.id), limit=PREDICTIONS_PER_MINUTE, window_seconds=60
    )
