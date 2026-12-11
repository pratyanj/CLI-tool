"""Tests for Modular Monolith architecture generation and add-feature compatibility."""

import ast
from pathlib import Path

from click.testing import CliRunner

from api_forge.cli import cli
from api_forge.config import ArchitectureType, AuthType, DatabaseType, ProjectConfig, TemplateStyle
from api_forge.features.injector import FeatureInjector, ProjectDetector
from api_forge.generators import get_generator
from api_forge.validators import validate_config


class TestModularMonolithConfig:
    """Test ProjectConfig and validation for modular-monolith."""

    def test_config_properties_and_split_requirements(self, tmp_output_dir):
        config = ProjectConfig(
            name="my_project",
            type=ArchitectureType.MODULAR_MONOLITH,
            auth=AuthType.JWT,
            database=DatabaseType.POSTGRES,
            celery=True,
            redis=True,
            docker=True,
            output_dir=tmp_output_dir,
        )
        assert config.is_modular_monolith
        assert not config.is_drf
        summary = config.summary_dict()
        assert summary["Architecture"] == "modular-monolith"
        assert "Template" not in summary

        split = config.get_split_requirements()
        assert any("djangorestframework-simplejwt" in r for r in split["base"])
        assert "-r base.txt" in split["development"]
        assert "-r base.txt" in split["production"]
        assert any("gunicorn" in r for r in split["production"])

    def test_non_default_template_warns(self, tmp_output_dir):
        config = ProjectConfig(
            name="my_project",
            type=ArchitectureType.MODULAR_MONOLITH,
            template=TemplateStyle.SIMPLE,
            output_dir=tmp_output_dir,
        )
        result = validate_config(config)
        assert result.is_valid
        assert any("modular-monolith" in w for w in result.warnings)


class TestModularMonolithGeneration:
    """Test complete modular-monolith project layout and generated code."""

    def test_full_structure_generation(self, tmp_output_dir):
        apps = ["users", "authentication", "customers", "orders", "payments"]
        config = ProjectConfig(
            name="my_project",
            type=ArchitectureType.MODULAR_MONOLITH,
            auth=AuthType.JWT,
            database=DatabaseType.POSTGRES,
            docker=True,
            swagger=True,
            celery=True,
            redis=True,
            github_actions=True,
            apps=apps,
            output_dir=tmp_output_dir,
        )
        gen = get_generator(config)
        gen.generate()
        root = config.project_dir

        # Config & split settings
        for rel in [
            "config/__init__.py",
            "config/urls.py",
            "config/asgi.py",
            "config/wsgi.py",
            "config/celery.py",
            "config/settings/__init__.py",
            "config/settings/base.py",
            "config/settings/development.py",
            "config/settings/production.py",
            "config/settings/test.py",
        ]:
            assert (root / rel).is_file(), f"Missing {rel}"

        # Domain module structure
        expected_singular = {
            "users": "user",
            "authentication": "authentication",
            "customers": "customer",
            "orders": "order",
            "payments": "payment",
        }
        for app_name, singular in expected_singular.items():
            for rel in [
                f"apps/{app_name}/__init__.py",
                f"apps/{app_name}/apps.py",
                f"apps/{app_name}/urls.py",
                f"apps/{app_name}/permissions.py",
                f"apps/{app_name}/validators.py",
                f"apps/{app_name}/admin.py",
                f"apps/{app_name}/tasks.py",
                f"apps/{app_name}/models/{singular}.py",
                f"apps/{app_name}/serializers/{singular}_serializer.py",
                f"apps/{app_name}/views/{singular}_view.py",
                f"apps/{app_name}/services/{singular}_service.py",
                f"apps/{app_name}/selectors/{singular}_selector.py",
                f"apps/{app_name}/repositories/{singular}_repository.py",
                f"apps/{app_name}/tests/test_models.py",
                f"apps/{app_name}/tests/test_services.py",
                f"apps/{app_name}/tests/test_views.py",
            ]:
                assert (root / rel).is_file(), f"Missing {rel}"

        # Shared & infrastructure packages
        for rel in [
            "shared/exceptions/base.py",
            "shared/middleware/request_id.py",
            "shared/pagination/standard.py",
            "shared/permissions/common.py",
            "shared/utils/base_model.py",
            "shared/utils/helpers.py",
            "shared/constants/common.py",
            "infrastructure/database/base.py",
            "infrastructure/cache/client.py",
            "infrastructure/messaging/events.py",
            "infrastructure/storage/base.py",
            "infrastructure/external_apis/base_client.py",
            "tests/integration/test_health.py",
            "tests/e2e/test_api_flow.py",
            "scripts/entrypoint.sh",
            "requirements/base.txt",
            "requirements/development.txt",
            "requirements/production.txt",
            "manage.py",
            ".env",
            ".env.example",
            ".gitignore",
            "Makefile",
            "Dockerfile",
            "docker-compose.yml",
            ".dockerignore",
            ".github/workflows/ci.yml",
            "README.md",
        ]:
            assert (root / rel).is_file(), f"Missing {rel}"

        # Check Docker, CI, Makefile point to split requirements and test settings
        assert "requirements/production.txt" in (root / "Dockerfile").read_text(encoding="utf-8")
        ci_text = (root / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
        assert "requirements/development.txt" in ci_text
        assert "DJANGO_ENV: test" in ci_text
        makefile_text = (root / "Makefile").read_text(encoding="utf-8")
        assert "requirements/development.txt" in makefile_text
        assert "DJANGO_ENV=test" in makefile_text

        # All generated Python files parse cleanly
        for py_file in root.rglob("*.py"):
            ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))

    def test_default_core_module_when_apps_omitted(self, tmp_output_dir):
        config = ProjectConfig(
            name="core_monolith",
            type=ArchitectureType.MODULAR_MONOLITH,
            output_dir=tmp_output_dir,
        )
        get_generator(config).generate()
        assert (config.project_dir / "apps" / "core" / "repositories" / "core_repository.py").is_file()


class TestModularMonolithFeatureInjectionAndCLI:
    """Test add-feature detection/injection and CLI commands for modular-monolith."""

    def test_add_feature_compatibility(self, tmp_output_dir):
        config = ProjectConfig(
            name="mod_app",
            type=ArchitectureType.MODULAR_MONOLITH,
            apps=["users"],
            output_dir=tmp_output_dir,
        )
        get_generator(config).generate()
        project_dir = config.project_dir

        detector = ProjectDetector(project_dir)
        assert detector.is_valid_project
        assert detector.info["has_requirements"]
        assert detector.info["has_split_requirements"]
        assert "users" in detector.info["existing_apps"]

        injector = FeatureInjector(project_dir)
        assert injector.add_docker()
        assert injector.add_celery()
        assert injector.add_github_actions()
        assert injector.add_deployment("render")

        assert "requirements/production.txt" in (project_dir / "Dockerfile").read_text(encoding="utf-8")
        assert "requirements/development.txt" in (project_dir / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
        assert "celery" in (project_dir / "requirements" / "base.txt").read_text(encoding="utf-8")
        assert "gunicorn" in (project_dir / "requirements" / "production.txt").read_text(encoding="utf-8")
        assert "requirements/production.txt" in (project_dir / "render.yaml").read_text(encoding="utf-8")

    def test_cli_create_and_list_templates(self, tmp_path):
        runner = CliRunner()
        res_list = runner.invoke(cli, ["list-templates"])
        assert res_list.exit_code == 0
        assert "modular-monolith" in res_list.output

        res_create = runner.invoke(cli, [
            "create-project", "mod_cli_test",
            "--type", "modular-monolith",
            "--apps", "users,orders",
            "--output-dir", str(tmp_path),
            "--dry-run",
        ])
        assert res_create.exit_code == 0
