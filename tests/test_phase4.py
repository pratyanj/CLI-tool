"""
Tests for Phase 4 features: custom apps, model templates, deployment, makefile.
"""

import tempfile
from pathlib import Path

import pytest
from click.testing import CliRunner

from api_forge.cli import cli
from api_forge.config import ProjectConfig, AuthType, ArchitectureType
from api_forge.generators import get_generator
from api_forge.features.model_templates import AVAILABLE_TEMPLATES


# ── Custom Apps ──────────────────────────────────────────────────


class TestCustomApps:
    """Test the --apps flag generates custom app names."""

    def test_custom_apps_in_config(self, tmp_output_dir):
        config = ProjectConfig(
            name="shop",
            apps=["users", "products"],
            output_dir=tmp_output_dir,
        )
        assert config.default_apps == ["users", "products"]

    def test_default_apps_when_empty(self, tmp_output_dir):
        config = ProjectConfig(
            name="shop",
            output_dir=tmp_output_dir,
        )
        assert config.default_apps == ["core"]

    def test_custom_apps_generation(self, tmp_output_dir):
        config = ProjectConfig(
            name="shop",
            apps=["users", "products"],
            output_dir=tmp_output_dir,
        )
        gen = get_generator(config)
        tracker = gen.generate()
        paths = tracker.get_relative_paths(config.project_dir)

        # Check custom apps exist
        assert any("users" in p for p in paths)
        assert any("products" in p for p in paths)
        # Check 'core' does NOT exist
        assert not any("apps\\core" in p or "apps/core" in p for p in paths)

    def test_cli_apps_option(self, tmp_path):
        runner = CliRunner()
        result = runner.invoke(cli, [
            "create-project", "testshop",
            "--apps", "users,products",
            "--output-dir", str(tmp_path),
            "--dry-run",
        ])
        assert result.exit_code == 0


# ── Model Templates ──────────────────────────────────────────────


class TestModelTemplates:
    """Test pre-built model template generation."""

    def test_available_templates_exist(self):
        assert "user_profile" in AVAILABLE_TEMPLATES
        assert "product" in AVAILABLE_TEMPLATES
        assert "blog" in AVAILABLE_TEMPLATES
        assert "order" in AVAILABLE_TEMPLATES
        assert "notification" in AVAILABLE_TEMPLATES

    def test_model_template_generation(self, tmp_output_dir):
        config = ProjectConfig(
            name="shop",
            models=["product"],
            output_dir=tmp_output_dir,
        )
        gen = get_generator(config)
        tracker = gen.generate()
        paths = tracker.get_relative_paths(config.project_dir)

        # Product app should be generated via model template
        assert any("products" in p and "models.py" in p for p in paths)
        assert any("products" in p and "admin.py" in p for p in paths)
        assert any("products" in p and "views.py" in p for p in paths)

    def test_multiple_model_templates(self, tmp_output_dir):
        config = ProjectConfig(
            name="platform",
            models=["user_profile", "blog", "notification"],
            output_dir=tmp_output_dir,
        )
        gen = get_generator(config)
        tracker = gen.generate()
        paths = tracker.get_relative_paths(config.project_dir)

        assert any("accounts" in p for p in paths)
        assert any("blog" in p for p in paths)
        assert any("notifications" in p for p in paths)

    def test_cli_models_option(self, tmp_path):
        runner = CliRunner()
        result = runner.invoke(cli, [
            "create-project", "testshop",
            "--models", "product,blog",
            "--output-dir", str(tmp_path),
            "--dry-run",
        ])
        assert result.exit_code == 0


# ── Deployment Configs ───────────────────────────────────────────


class TestDeployment:
    """Test deployment configuration generation."""

    def test_heroku_deployment(self, tmp_output_dir):
        config = ProjectConfig(
            name="shop",
            deploy="heroku",
            output_dir=tmp_output_dir,
        )
        gen = get_generator(config)
        tracker = gen.generate()
        paths = tracker.get_relative_paths(config.project_dir)

        assert any("Procfile" in p for p in paths)
        assert any("runtime.txt" in p for p in paths)
        assert any("app.json" in p for p in paths)
        assert any("heroku.py" in p for p in paths)

    def test_railway_deployment(self, tmp_output_dir):
        config = ProjectConfig(
            name="shop",
            deploy="railway",
            output_dir=tmp_output_dir,
        )
        gen = get_generator(config)
        tracker = gen.generate()
        paths = tracker.get_relative_paths(config.project_dir)

        assert any("railway.toml" in p for p in paths)
        assert any("railway.json" in p for p in paths)
        assert any("nixpacks.toml" in p for p in paths)

    def test_render_deployment(self, tmp_output_dir):
        config = ProjectConfig(
            name="shop",
            deploy="render",
            output_dir=tmp_output_dir,
        )
        gen = get_generator(config)
        tracker = gen.generate()
        paths = tracker.get_relative_paths(config.project_dir)

        assert any("render.yaml" in p for p in paths)
        assert any("build.sh" in p for p in paths)

    def test_no_deployment(self, tmp_output_dir):
        config = ProjectConfig(
            name="shop",
            deploy="none",
            output_dir=tmp_output_dir,
        )
        gen = get_generator(config)
        tracker = gen.generate()
        paths = tracker.get_relative_paths(config.project_dir)

        assert not any("Procfile" in p for p in paths)
        assert not any("railway.toml" in p for p in paths)
        assert not any("render.yaml" in p for p in paths)

    def test_deploy_requirements(self, tmp_output_dir):
        config = ProjectConfig(
            name="shop",
            deploy="heroku",
            output_dir=tmp_output_dir,
        )
        reqs = config.get_requirements()
        assert any("gunicorn" in r for r in reqs)
        assert any("whitenoise" in r for r in reqs)
        assert any("dj-database-url" in r for r in reqs)


# ── Makefile ─────────────────────────────────────────────────────


class TestMakefile:
    """Test Makefile generation."""

    def test_makefile_always_generated(self, tmp_output_dir):
        config = ProjectConfig(
            name="shop",
            output_dir=tmp_output_dir,
        )
        gen = get_generator(config)
        tracker = gen.generate()
        paths = tracker.get_relative_paths(config.project_dir)

        assert any("Makefile" in p for p in paths)

    def test_makefile_content(self, tmp_output_dir):
        config = ProjectConfig(
            name="shop",
            docker=True,
            celery=True,
            redis=True,
            swagger=True,
            output_dir=tmp_output_dir,
        )
        gen = get_generator(config)
        gen.generate()

        makefile = config.project_dir / "Makefile"
        assert makefile.exists()
        content = makefile.read_text()

        # Check core targets
        assert "install:" in content
        assert "run:" in content
        assert "migrate:" in content
        assert "test:" in content
        assert "lint:" in content
        assert "shell:" in content
        # Check conditional targets
        assert "celery:" in content
        assert "docker-up:" in content
        assert "schema:" in content


# ── Config Summary ───────────────────────────────────────────────


class TestConfigSummary:
    """Test that new fields appear in config summary."""

    def test_apps_in_summary(self, tmp_output_dir):
        config = ProjectConfig(
            name="shop",
            apps=["users", "products"],
            output_dir=tmp_output_dir,
        )
        summary = config.summary_dict()
        assert "Custom Apps" in summary

    def test_models_in_summary(self, tmp_output_dir):
        config = ProjectConfig(
            name="shop",
            models=["product"],
            output_dir=tmp_output_dir,
        )
        summary = config.summary_dict()
        assert "Model Templates" in summary

    def test_deploy_in_summary(self, tmp_output_dir):
        config = ProjectConfig(
            name="shop",
            deploy="heroku",
            output_dir=tmp_output_dir,
        )
        summary = config.summary_dict()
        assert "Deploy Target" in summary

    def test_no_deploy_not_in_summary(self, tmp_output_dir):
        config = ProjectConfig(
            name="shop",
            output_dir=tmp_output_dir,
        )
        summary = config.summary_dict()
        assert "Deploy Target" not in summary


# ── CLI Commands ─────────────────────────────────────────────────


class TestNewCLICommands:
    """Test new CLI commands and options."""

    def test_list_models_command(self):
        runner = CliRunner()
        result = runner.invoke(cli, ["list-models"])
        assert result.exit_code == 0
        assert "user_profile" in result.output
        assert "product" in result.output

    def test_create_project_help_shows_new_options(self):
        runner = CliRunner()
        result = runner.invoke(cli, ["create-project", "--help"])
        assert result.exit_code == 0
        assert "--apps" in result.output
        assert "--models" in result.output
        assert "--deploy" in result.output
        assert "--interactive" in result.output
