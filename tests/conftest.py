"""
Shared test fixtures and configuration.
"""

import pytest
import shutil
from pathlib import Path

from api_forge.config import ProjectConfig


@pytest.fixture
def tmp_output_dir(tmp_path):
    """Provide a temporary output directory for test generation."""
    output = tmp_path / "test_output"
    output.mkdir()
    yield output
    # Cleanup
    if output.exists():
        shutil.rmtree(output)


@pytest.fixture
def default_config(tmp_output_dir):
    """A minimal default ProjectConfig for testing."""
    return ProjectConfig(
        name="test_project",
        output_dir=tmp_output_dir,
    )


@pytest.fixture
def jwt_config(tmp_output_dir):
    """Config with JWT auth enabled."""
    from api_forge.config import AuthType
    return ProjectConfig(
        name="test_jwt_project",
        auth=AuthType.JWT,
        output_dir=tmp_output_dir,
    )


@pytest.fixture
def full_config(tmp_output_dir):
    """Config with all features enabled."""
    from api_forge.config import AuthType, DatabaseType
    return ProjectConfig(
        name="test_full_project",
        auth=AuthType.JWT,
        database=DatabaseType.POSTGRES,
        docker=True,
        swagger=True,
        celery=True,
        redis=True,
        github_actions=True,
        output_dir=tmp_output_dir,
    )
