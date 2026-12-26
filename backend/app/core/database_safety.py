"""Fail-closed validation for destructive integration-test database targets."""

from sqlalchemy.engine import make_url


def is_safe_test_database_configuration(
    *,
    test_database_url: str | None,
    app_environment: str | None,
    mutation_opt_in: str | None,
    disposable_acknowledgement: str | None,
) -> bool:
    """Require explicit test mode, mutation consent, and a named disposable PG DB."""

    if (
        not test_database_url
        or app_environment != "test"
        or mutation_opt_in != "1"
        or disposable_acknowledgement != "YES"
    ):
        return False

    try:
        parsed_url = make_url(test_database_url)
        backend_name = parsed_url.get_backend_name()
    except Exception:
        return False

    database_name = parsed_url.database
    try:
        port = parsed_url.port
    except Exception:
        return False
    return bool(
        backend_name == "postgresql"
        and parsed_url.drivername == "postgresql+asyncpg"
        and parsed_url.host
        and (port is None or 1 <= port <= 65535)
        and database_name
        and "test" in database_name.casefold()
        and "disposable" in database_name.casefold()
    )
