"""
Tests for add-feature command and plugin system.
"""

import tempfile
from pathlib import Path

import pytest
from click.testing import CliRunner

from api_forge.cli import cli
from api_forge.config import ProjectConfig
from api_forge.generators import get_generator


@pytest.fixture
def generated_project(tmp_output_dir):
    """Generate a basic project and return its path."""
    config = ProjectConfig(name="testproj", output_dir=tmp_output_dir)
    gen = get_generator(config)
    gen.generate()
    return tmp_output_dir / "testproj"


class TestProjectDetector:
    """Test project detection logic."""

    def test_detects_valid_project(self, generated_project):
        from api_forge.features.injector import ProjectDetector

        detector = ProjectDetector(generated_project)
        assert detector.is_valid_project

    def test_detects_manage_py(self, generated_project):
        from api_forge.features.injector import ProjectDetector

        detector = ProjectDetector(generated_project)
        assert detector.info["has_manage_py"]

    def test_detects_existing_apps(self, generated_project):
        from api_forge.features.injector import ProjectDetector

        detector = ProjectDetector(generated_project)
        assert "core" in detector.info["existing_apps"]

    def test_detects_swagger(self, generated_project):
        from api_forge.features.injector import ProjectDetector

        detector = ProjectDetector(generated_project)
        assert detector.info["has_swagger"]

    def test_detects_no_docker(self, generated_project):
        from api_forge.features.injector import ProjectDetector

        detector = ProjectDetector(generated_project)
        assert not detector.info["has_docker"]

    def test_invalid_project(self, tmp_output_dir):
        from api_forge.features.injector import ProjectDetector

        detector = ProjectDetector(tmp_output_dir)
        assert not detector.is_valid_project


class TestFeatureInjector:
    """Test feature injection into existing projects."""

    def test_add_docker(self, generated_project):
        from api_forge.features.injector import FeatureInjector

        injector = FeatureInjector(generated_project)
        result = injector.add_docker()
        assert result is True
        assert (generated_project / "Dockerfile").exists()
        assert (generated_project / "docker-compose.yml").exists()

    def test_add_docker_idempotent(self, generated_project):
        from api_forge.features.injector import FeatureInjector

        injector = FeatureInjector(generated_project)
        injector.add_docker()

        # Re-detect and try again
        injector2 = FeatureInjector(generated_project)
        result = injector2.add_docker()
        assert result is False

    def test_add_celery(self, generated_project):
        from api_forge.features.injector import FeatureInjector

        injector = FeatureInjector(generated_project)
        result = injector.add_celery()
        assert result is True
        assert (generated_project / "config" / "celery.py").exists()

    def test_add_github_actions(self, generated_project):
        from api_forge.features.injector import FeatureInjector

        injector = FeatureInjector(generated_project)
        result = injector.add_github_actions()
        assert result is True
        assert (generated_project / ".github" / "workflows" / "ci.yml").exists()

    def test_add_deployment_heroku(self, generated_project):
        from api_forge.features.injector import FeatureInjector

        injector = FeatureInjector(generated_project)
        result = injector.add_deployment("heroku")
        assert result is True
        assert (generated_project / "Procfile").exists()

    def test_add_model_templates(self, generated_project):
        from api_forge.features.injector import FeatureInjector

        injector = FeatureInjector(generated_project)
        result = injector.add_model_templates(["user_profile"])
        assert result is True
        assert (generated_project / "apps" / "accounts" / "models.py").exists()

    def test_add_model_templates_skips_existing(self, generated_project):
        from api_forge.features.injector import FeatureInjector

        # core app already exists
        injector = FeatureInjector(generated_project)
        # Request a template whose app (accounts) doesn't exist - should work
        result = injector.add_model_templates(["user_profile"])
        assert result is True

    def test_add_makefile(self, generated_project):
        from api_forge.features.injector import FeatureInjector

        # Our base generator already creates a Makefile, so this should skip
        injector = FeatureInjector(generated_project)
        result = injector.add_makefile()
        assert result is False  # Already exists

    def test_requirements_updated(self, generated_project):
        from api_forge.features.injector import FeatureInjector

        injector = FeatureInjector(generated_project)
        injector.add_docker()

        req_content = (generated_project / "requirements.txt").read_text()
        assert "gunicorn" in req_content

    def test_changes_tracked(self, generated_project):
        from api_forge.features.injector import FeatureInjector

        injector = FeatureInjector(generated_project)
        injector.add_docker()
        injector.add_github_actions()
        assert len(injector.changes) >= 2


class TestPluginSystem:
    """Test the plugin manager."""

    def test_plugin_manager_init(self):
        from api_forge.plugins import PluginManager

        manager = PluginManager()
        assert not manager.has_plugins

    def test_plugin_discovery(self):
        from api_forge.plugins import get_plugin_manager

        manager = get_plugin_manager()
        manager.discover()
        # No plugins installed, but discovery should work
        assert manager.summary() is not None

    def test_plugin_groups(self):
        from api_forge.plugins import PluginManager, EP_GENERATORS, EP_FEATURES, EP_MODEL_TEMPLATES

        manager = PluginManager()
        manager.discover()
        assert len(manager.get_generators()) == 0
        assert len(manager.get_features()) == 0
        assert len(manager.get_model_templates()) == 0


class TestAddFeatureCLI:
    """Test the add-feature CLI command."""

    def test_add_feature_help(self):
        runner = CliRunner()
        result = runner.invoke(cli, ["add-feature", "--help"])
        assert result.exit_code == 0
        assert "docker" in result.output
        assert "celery" in result.output
        assert "deploy-heroku" in result.output

    def test_list_plugins_command(self):
        runner = CliRunner()
        result = runner.invoke(cli, ["list-plugins"])
        assert result.exit_code == 0
        assert "plugin" in result.output.lower()
