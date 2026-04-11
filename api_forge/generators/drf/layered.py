"""
Layered DRF Generator (Option B).

Generates a layered clean project structure where each app's
concerns are separated into subdirectories:
  models/, views/, serializers/, services/, selectors/, tests/

Best for: professional APIs, team development, clean architecture.
"""

from __future__ import annotations

from api_forge.generators.base import BaseGenerator
from api_forge.utils.file_ops import create_directory, create_file, ensure_init_file
from api_forge.utils.naming import to_pascal_case


class LayeredDRFGenerator(BaseGenerator):
    """Generator for the layered (clean architecture) DRF project template."""

    def get_app_names(self) -> list[str]:
        return self.config.default_apps

    def create_apps(self) -> None:
        """Create apps with layered directory structure."""
        apps_dir = self.project_root / "apps"

        for app_name in self.get_app_names():
            app_dir = apps_dir / app_name
            self._create_layered_app(app_dir, app_name)

    def _create_layered_app(self, app_dir, app_name: str):
        """Create a single app with layered subdirectories."""
        create_directory(app_dir, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)
        ensure_init_file(app_dir, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)

        # apps.py stays at app root
        self._write_app_apps_config(app_dir, app_name)

        # ── Create subdirectories with files ──
        subdirs = {
            "models": self._write_layered_models,
            "views": self._write_layered_views,
            "serializers": self._write_layered_serializers,
            "services": self._write_layered_services,
            "selectors": self._write_layered_selectors,
            "tests": self._write_layered_tests,
        }

        for subdir_name, writer_fn in subdirs.items():
            subdir = app_dir / subdir_name
            create_directory(subdir, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)
            writer_fn(subdir, app_name)

        # Flat files that don't need subdirectories
        self._write_app_urls(app_dir, app_name)
        self._write_app_admin(app_dir, app_name)
        self._write_app_permissions(app_dir, app_name)
        self._write_app_constants(app_dir, app_name)
        self._write_app_tasks(app_dir, app_name)

    def _write_layered_models(self, models_dir, app_name: str):
        """Write models as a package: models/__init__.py + models/base.py"""
        init_content = '''"""
Models package.

Import your models here so Django can discover them.
"""

# from apps.{app_name}.models.base import BaseModel
# from apps.{app_name}.models.example import Example
'''.replace("{app_name}", app_name)

        base_content = f'''"""
Base model for the {app_name} app.
"""
from django.db import models


class BaseModel(models.Model):
    """
    Abstract base model providing common timestamp fields.
    Extend this for all models in this app.
    """
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True
'''

        create_file(models_dir / "__init__.py", init_content, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)
        create_file(models_dir / "base.py", base_content, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)

    def _write_layered_views(self, views_dir, app_name: str):
        """Write views as a package."""
        init_content = f'''"""
Views package for {app_name}.

Import your views here for clean URL imports.
"""
from apps.{app_name}.views.health import HealthCheckView

__all__ = ["HealthCheckView"]
'''

        health_content = f'''"""
Health check view for the {app_name} app.
"""
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView


class HealthCheckView(APIView):
    """Simple health check endpoint."""

    permission_classes = []

    def get(self, request):
        return Response(
            {{"status": "healthy", "app": "{app_name}"}},
            status=status.HTTP_200_OK,
        )
'''
        create_file(views_dir / "__init__.py", init_content, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)
        create_file(views_dir / "health.py", health_content, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)

    def _write_layered_serializers(self, serializers_dir, app_name: str):
        """Write serializers as a package."""
        init_content = f'''"""
Serializers package for {app_name}.

Import your serializers here.
"""

# from apps.{app_name}.serializers.example import ExampleSerializer
'''
        create_file(serializers_dir / "__init__.py", init_content, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)

    def _write_layered_services(self, services_dir, app_name: str):
        """Write services as a package."""
        init_content = f'''"""
Service layer package for {app_name}.

Business logic goes here — keep views thin.
"""

# from apps.{app_name}.services.example import ExampleService
'''
        create_file(services_dir / "__init__.py", init_content, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)

    def _write_layered_selectors(self, selectors_dir, app_name: str):
        """Write selectors as a package."""
        init_content = f'''"""
Selectors (query layer) package for {app_name}.

Complex queries and data retrieval logic goes here.
"""

# from apps.{app_name}.selectors.example import ExampleSelector
'''
        create_file(selectors_dir / "__init__.py", init_content, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)

    def _write_layered_tests(self, tests_dir, app_name: str):
        """Write tests as a package."""
        class_name = to_pascal_case(app_name)
        init_content = f'''"""
Tests package for {app_name}.
"""
'''
        health_test = f'''"""
Tests for the {app_name} health check endpoint.
"""
from rest_framework.test import APITestCase, APIClient
from rest_framework import status


class {class_name}HealthCheckTest(APITestCase):
    """Test the health check endpoint."""

    def setUp(self):
        self.client = APIClient()

    def test_health_check_returns_200(self):
        response = self.client.get("/api/v1/{app_name}/health/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["status"], "healthy")
'''
        create_file(tests_dir / "__init__.py", init_content, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)
        create_file(tests_dir / "test_health.py", health_test, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)
