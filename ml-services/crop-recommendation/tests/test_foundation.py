from pathlib import Path

import crop_recommendation
from crop_recommendation.config import PROJECT_ROOT, get_settings


def test_package_and_configuration_import() -> None:
    assert crop_recommendation.__doc__
    settings = get_settings()
    assert settings.project_root == PROJECT_ROOT
    assert settings.artifacts_dir == PROJECT_ROOT / "artifacts"


def test_expected_package_structure_exists() -> None:
    expected_paths = (
        "data/__init__.py",
        "features/__init__.py",
        "models/__init__.py",
        "evaluation/__init__.py",
        "inference/__init__.py",
    )
    package_root = Path(crop_recommendation.__file__).parent
    assert all((package_root / path).is_file() for path in expected_paths)
