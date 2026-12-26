"""Database-free tests for the destructive integration-test target gate."""

from pathlib import Path

import pytest

from app.core.database_safety import is_safe_test_database_configuration


def _configuration(**overrides: str | None) -> dict[str, str | None]:
    values: dict[str, str | None] = {
        "test_database_url": "postgresql+asyncpg://127.0.0.1:5432/krishinect_test_disposable",
        "app_environment": "test",
        "mutation_opt_in": "1",
        "disposable_acknowledgement": "YES",
    }
    values.update(overrides)
    return values


def test_explicit_disposable_postgres_target_is_accepted() -> None:
    assert is_safe_test_database_configuration(**_configuration())


def test_conftest_installs_selected_or_blocked_url_before_settings_import() -> None:
    conftest = Path(__file__).parents[1] / "tests" / "conftest.py"
    source = conftest.read_text(encoding="utf-8")
    settings_import = source.index("from app.core.config import get_settings")
    safe_url_assignment = source.index('os.environ["DATABASE_URL"] = _test_database_url')
    blocked_url_assignment = source.index('os.environ["DATABASE_URL"] = "postgresql+asyncpg://blocked:blocked@127.0.0.1:1/blocked"')

    assert safe_url_assignment < settings_import
    assert blocked_url_assignment < settings_import
    assert 'os.environ.get("DATABASE_URL")' not in source


@pytest.mark.parametrize(
    "override",
    [
        {"test_database_url": None},
        {"test_database_url": "not a database url"},
        {"test_database_url": "sqlite+aiosqlite:///krishinect_test_disposable"},
        {"test_database_url": "postgresql://localhost:5432/krishinect_test_disposable"},
        {"test_database_url": "postgresql+asyncpg:///krishinect_test_disposable"},
        {"test_database_url": "postgresql+asyncpg://localhost:99999/krishinect_test_disposable"},
        {"test_database_url": "postgresql+asyncpg://localhost:5432/krishinect"},
        {"test_database_url": "postgresql+asyncpg://localhost:5432/krishinect_disposable"},
        {"app_environment": "development"},
        {"app_environment": None},
        {"mutation_opt_in": "0"},
        {"mutation_opt_in": None},
        {"disposable_acknowledgement": "NO"},
        {"disposable_acknowledgement": None},
    ],
)
def test_unsafe_database_configurations_are_rejected(override: dict[str, str | None]) -> None:
    assert not is_safe_test_database_configuration(**_configuration(**override))
