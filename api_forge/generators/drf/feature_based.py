"""
Feature-Based DRF Generator (Option C).

Generates a feature-based modular structure where apps are organized
by business domain. Includes a `common` app with shared utilities.

Best for: medium-large projects, balanced architecture.
"""

from __future__ import annotations

from api_forge.generators.base import BaseGenerator
from api_forge.utils.file_ops import create_directory, create_file, ensure_init_file


class FeatureBasedDRFGenerator(BaseGenerator):
    """Generator for the feature-based (modular) DRF project template."""

    def get_app_names(self) -> list[str]:
        apps = self.config.default_apps.copy()
        if "common" not in apps:
            apps.insert(0, "common")
        return apps

    def create_apps(self) -> None:
        """Create apps with feature-based structure + shared common app."""
        apps_dir = self.project_root / "apps"

        for app_name in self.get_app_names():
            app_dir = apps_dir / app_name

            if app_name == "common":
                self._create_common_app(app_dir)
            else:
                self._create_simple_app(app_dir, app_name)

    def _create_common_app(self, app_dir):
        """Create the shared common app with reusable utilities."""
        create_directory(app_dir, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)
        ensure_init_file(app_dir, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)

        self._write_app_apps_config(app_dir, "common")

        # Base model
        base_model = '''"""
Shared base model for all apps.
"""
from django.db import models


class BaseModel(models.Model):
    """Abstract base model with timestamps."""

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True
'''
        create_file(app_dir / "base_model.py", base_model, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)

        # Pagination
        pagination = '''"""
Custom pagination classes.
"""
from rest_framework.pagination import PageNumberPagination


class StandardPagination(PageNumberPagination):
    """Standard pagination with configurable page size."""

    page_size = 20
    page_size_query_param = "page_size"
    max_page_size = 100
'''
        create_file(app_dir / "pagination.py", pagination, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)

        # Exceptions
        exceptions = '''"""
Custom exception handlers and classes.
"""
from rest_framework.exceptions import APIException
from rest_framework import status


class ServiceUnavailable(APIException):
    status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    default_detail = "Service temporarily unavailable. Try again later."
    default_code = "service_unavailable"


class ConflictError(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_detail = "A conflict occurred."
    default_code = "conflict"
'''
        create_file(app_dir / "exceptions.py", exceptions, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)

        # Mixins
        mixins = '''"""
Reusable view mixins.
"""
from rest_framework.response import Response
from rest_framework import status


class MultiSerializerMixin:
    """
    Use different serializers for different actions.

    Usage:
        class MyView(MultiSerializerMixin, GenericAPIView):
            serializer_classes = {
                "list": ListSerializer,
                "create": CreateSerializer,
                "default": DefaultSerializer,
            }
    """

    serializer_classes: dict = {}

    def get_serializer_class(self):
        action = getattr(self, "action", None) or self.request.method.lower()
        return self.serializer_classes.get(action, self.serializer_classes.get("default"))
'''
        create_file(app_dir / "mixins.py", mixins, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)

        # Utils
        utils = '''"""
Shared utility functions.
"""
import uuid


def generate_unique_id() -> str:
    """Generate a short unique identifier."""
    return uuid.uuid4().hex[:12]
'''
        create_file(app_dir / "utils.py", utils, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)
