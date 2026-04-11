"""
Tests for input validators.
"""

import pytest
from pathlib import Path

from api_forge.validators import (
    validate_project_name,
    validate_service_name,
    validate_config,
    apply_auto_corrections,
)
from api_forge.config import (
    ProjectConfig,
    ArchitectureType,
    AuthType,
)


class TestProjectNameValidation:
    """Tests for project name validation."""

    def test_valid_name(self):
        result = validate_project_name("my_project")
        assert result.is_valid

    def test_valid_single_word(self):
        result = validate_project_name("shop")
        assert result.is_valid

    def test_empty_name_fails(self):
        result = validate_project_name("")
        assert not result.is_valid

    def test_starts_with_digit_fails(self):
        result = validate_project_name("123app")
        assert not result.is_valid

    def test_python_keyword_fails(self):
        result = validate_project_name("import")
        assert not result.is_valid

    def test_django_reserved_fails(self):
        result = validate_project_name("admin")
        assert not result.is_valid

    def test_hyphenated_name_fails(self):
        result = validate_project_name("my-project")
        assert not result.is_valid

    def test_module_shadow_warns(self):
        result = validate_project_name("django")
        assert len(result.warnings) > 0 or not result.is_valid

    def test_long_name_warns(self):
        result = validate_project_name("a" * 51)
        assert any("characters" in w for w in result.warnings)


class TestServiceNameValidation:
    """Tests for service name validation."""

    def test_valid_service_name(self):
        result = validate_service_name("users")
        assert result.is_valid

    def test_empty_service_name_fails(self):
        result = validate_service_name("")
        assert not result.is_valid

    def test_reserved_service_name_fails(self):
        result = validate_service_name("admin")
        assert not result.is_valid


class TestConfigValidation:
    """Tests for full config validation."""

    def test_valid_drf_config(self, tmp_output_dir):
        config = ProjectConfig(name="myshop", output_dir=tmp_output_dir)
        result = validate_config(config)
        assert result.is_valid

    def test_microservices_without_services_fails(self, tmp_output_dir):
        config = ProjectConfig(
            name="platform",
            type=ArchitectureType.MICROSERVICES,
            services=[],
            output_dir=tmp_output_dir,
        )
        result = validate_config(config)
        assert not result.is_valid

    def test_microservices_with_services_passes(self, tmp_output_dir):
        config = ProjectConfig(
            name="platform",
            type=ArchitectureType.MICROSERVICES,
            services=["users", "orders"],
            output_dir=tmp_output_dir,
        )
        result = validate_config(config)
        assert result.is_valid

    def test_duplicate_services_fails(self, tmp_output_dir):
        config = ProjectConfig(
            name="platform",
            type=ArchitectureType.MICROSERVICES,
            services=["users", "users"],
            output_dir=tmp_output_dir,
        )
        result = validate_config(config)
        assert not result.is_valid

    def test_single_service_warns(self, tmp_output_dir):
        config = ProjectConfig(
            name="platform",
            type=ArchitectureType.MICROSERVICES,
            services=["users"],
            output_dir=tmp_output_dir,
        )
        result = validate_config(config)
        assert len(result.warnings) > 0

    def test_celery_without_redis_warns(self, tmp_output_dir):
        config = ProjectConfig(
            name="myshop",
            celery=True,
            redis=False,
            output_dir=tmp_output_dir,
        )
        result = validate_config(config)
        assert any("Redis" in w or "broker" in w for w in result.warnings)


class TestAutoCorrections:
    """Tests for auto-correction logic."""

    def test_celery_enables_redis(self, tmp_output_dir):
        config = ProjectConfig(
            name="myshop",
            celery=True,
            redis=False,
            output_dir=tmp_output_dir,
        )
        corrections = apply_auto_corrections(config)
        assert config.redis is True
        assert len(corrections) > 0
