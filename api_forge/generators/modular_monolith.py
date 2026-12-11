"""
Modular Monolith Generator.

Generates a clean Domain-Driven Modular Monolith project structure:
  - config/          Split settings (base, development, production, test), urls, wsgi, asgi
  - apps/            Isolated domain modules (models, serializers, views, services, selectors, repositories, tests)
  - shared/          Cross-cutting exceptions, middleware, pagination, permissions, utils, constants
  - infrastructure/  Database base repository, cache, messaging event bus, storage, external APIs
  - tests/           Project-level integration/ and e2e/ test suites
  - scripts/         Container/server entrypoint scripts
  - requirements/    Split base.txt, development.txt, production.txt
"""

from __future__ import annotations

from pathlib import Path

from api_forge.generators.base import BaseGenerator
from api_forge.utils.file_ops import (
    create_directory,
    create_file,
    ensure_init_file,
)
from api_forge.utils.naming import singularize, to_pascal_case


class ModularMonolithGenerator(BaseGenerator):
    """Generator for the Modular Monolith architecture."""

    def get_app_names(self) -> list[str]:
        return self.config.default_apps

    # ── Skeleton & Apps ──────────────────────────────────────────

    def _create_project_skeleton(self):
        """Create base directories including shared, infrastructure, tests, scripts, requirements."""
        super()._create_project_skeleton()
        for rel in [
            "shared",
            "infrastructure",
            "tests",
            "tests/integration",
            "tests/e2e",
            "scripts",
            "requirements",
        ]:
            d = self.project_root / rel
            create_directory(d, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)
            if rel not in ("scripts", "requirements"):
                ensure_init_file(d, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)

    def create_apps(self) -> None:
        """Create domain modules, shared packages, infrastructure adapters, scripts, and root tests."""
        apps_dir = self.project_root / "apps"
        for app_name in self.get_app_names():
            self._create_domain_module(apps_dir / app_name, app_name)

        self._create_shared_packages()
        self._create_infrastructure_packages()
        self._create_root_tests()
        self._create_scripts()

    # ── Settings Overrides (development, production, test) ───────

    def _write_settings(self, ctx: dict):
        """Generate split settings: __init__.py, base.py, development.py, production.py, test.py."""
        settings_dir = self.project_root / "config" / "settings"

        init_content = '''"""
Django settings package.

Routes settings based on DJANGO_ENV: development (default), production, or test.
"""
import os

env = os.environ.get("DJANGO_ENV", "development")

if env == "production":
    from config.settings.production import *  # noqa: F401, F403
elif env == "test":
    from config.settings.test import *  # noqa: F401, F403
else:
    from config.settings.development import *  # noqa: F401, F403
'''
        create_file(
            settings_dir / "__init__.py",
            init_content,
            tracker=self.tracker,
            dry_run=self.config.dry_run,
            verbose=self.config.verbose,
        )

        installed_apps_entries = self._build_installed_apps(ctx)
        middleware_entries = self._build_middleware(ctx)
        rest_framework_config = self._build_rest_framework_config(ctx)

        base_content = f'''"""
Base settings for {self.config.name} (Modular Monolith).

Shared across development, production, and test environments.
"""
from pathlib import Path

from decouple import Csv, config

BASE_DIR = Path(__file__).resolve().parent.parent.parent

SECRET_KEY = config("SECRET_KEY", default="{self.config.secret_key}")
DEBUG = config("DEBUG", default=True, cast=bool)
ALLOWED_HOSTS = config("ALLOWED_HOSTS", default="127.0.0.1,localhost", cast=Csv())

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "corsheaders",
{installed_apps_entries}
{self._format_local_apps(ctx)}]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
{middleware_entries}    "shared.middleware.request_id.RequestIDMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {{
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {{
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        }},
    }},
]

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

{self._build_database_config(ctx)}

AUTH_PASSWORD_VALIDATORS = [
    {{"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"}},
    {{"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"}},
    {{"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"}},
    {{"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"}},
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

{rest_framework_config}

CORS_ALLOWED_ORIGINS = config(
    "CORS_ALLOWED_ORIGINS",
    default="http://localhost:3000,http://127.0.0.1:3000",
    cast=Csv(),
)
CORS_ALLOW_CREDENTIALS = True
{self._build_celery_config(ctx)}{self._build_redis_config(ctx)}{self._build_swagger_config(ctx)}'''
        create_file(
            settings_dir / "base.py",
            base_content,
            tracker=self.tracker,
            dry_run=self.config.dry_run,
            verbose=self.config.verbose,
        )

        development_content = f'''"""Development settings for {self.config.name}."""
from config.settings.base import *  # noqa: F401, F403

DEBUG = True
EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
CORS_ALLOW_ALL_ORIGINS = True
'''
        production_content = f'''"""Production settings for {self.config.name}."""
from config.settings.base import *  # noqa: F401, F403

DEBUG = False
SECURE_BROWSER_XSS_FILTER = True
SECURE_CONTENT_TYPE_NOSNIFF = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
X_FRAME_OPTIONS = "DENY"
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
'''
        test_content = f'''"""Test settings for {self.config.name}."""
from config.settings.base import *  # noqa: F401, F403

DEBUG = False
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
'''
        for filename, content in [
            ("development.py", development_content),
            ("production.py", production_content),
            ("test.py", test_content),
        ]:
            create_file(
                settings_dir / filename,
                content,
                tracker=self.tracker,
                dry_run=self.config.dry_run,
                verbose=self.config.verbose,
            )

    def _build_rest_framework_config(self, ctx: dict) -> str:
        """Include custom exception handler and pagination from shared/."""
        auth_classes = []
        if ctx["uses_jwt"]:
            auth_classes.append("        'rest_framework_simplejwt.authentication.JWTAuthentication',")
        if ctx["uses_session_auth"]:
            auth_classes.append("        'rest_framework.authentication.SessionAuthentication',")

        auth_block = ""
        if auth_classes:
            auth_block = "    'DEFAULT_AUTHENTICATION_CLASSES': [\n" + "\n".join(auth_classes) + "\n    ],\n"

        schema_block = ""
        if ctx["swagger"]:
            schema_block = "    'DEFAULT_SCHEMA_CLASS': 'drf_spectacular.openapi.AutoSchema',\n"

        return f"""REST_FRAMEWORK = {{
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
    ],
{auth_block}{schema_block}    'DEFAULT_PAGINATION_CLASS': 'shared.pagination.standard.StandardPagination',
    'EXCEPTION_HANDLER': 'shared.exceptions.base.custom_exception_handler',
}}"""

    # ── Domain Module Scaffolding ────────────────────────────────

    def _create_domain_module(self, app_dir: Path, app_name: str):
        """Create one isolated domain module under apps/<app_name>/."""
        singular = singularize(app_name)
        class_name = to_pascal_case(singular)
        app_pascal = to_pascal_case(app_name)

        create_directory(app_dir, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)
        ensure_init_file(app_dir, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)
        self._write_app_apps_config(app_dir, app_name)

        packages: dict[str, dict[str, str]] = {
            "models": {
                "__init__.py": f'"""Models for {app_name} module."""\n# from apps.{app_name}.models.{singular} import {class_name}\n',
                f"{singular}.py": self._domain_model_code(app_name, singular, class_name),
            },
            "serializers": {
                "__init__.py": f'"""Serializers for {app_name} module."""\n# from apps.{app_name}.serializers.{singular}_serializer import {class_name}Serializer\n',
                f"{singular}_serializer.py": self._domain_serializer_code(app_name, singular, class_name),
            },
            "views": {
                "__init__.py": f'"""Views for {app_name} module."""\nfrom apps.{app_name}.views.{singular}_view import HealthCheckView\n\n__all__ = ["HealthCheckView"]\n',
                f"{singular}_view.py": self._domain_view_code(app_name, singular, class_name),
            },
            "services": {
                "__init__.py": f'"""Service layer (write operations & domain rules) for {app_name}."""\n# from apps.{app_name}.services.{singular}_service import {class_name}Service\n',
                f"{singular}_service.py": self._domain_service_code(app_name, singular, class_name),
            },
            "selectors": {
                "__init__.py": f'"""Selector layer (read queries) for {app_name}."""\n# from apps.{app_name}.selectors.{singular}_selector import {class_name}Selector\n',
                f"{singular}_selector.py": self._domain_selector_code(app_name, singular, class_name),
            },
            "repositories": {
                "__init__.py": f'"""Data access repositories for {app_name}."""\n# from apps.{app_name}.repositories.{singular}_repository import {class_name}Repository\n',
                f"{singular}_repository.py": self._domain_repository_code(app_name, singular, class_name),
            },
            "tests": {
                "__init__.py": "",
                "test_models.py": f'"""Model tests for {app_name}."""\nfrom django.test import TestCase\n\n\nclass {app_pascal}ModelTests(TestCase):\n    def test_placeholder(self):\n        self.assertTrue(True)\n',
                "test_services.py": f'"""Service tests for {app_name}."""\nfrom django.test import TestCase\n\n\nclass {app_pascal}ServiceTests(TestCase):\n    def test_placeholder(self):\n        self.assertTrue(True)\n',
                "test_views.py": self._domain_test_views_code(app_name, app_pascal),
            },
        }

        self._write_package_map(app_dir, packages)

        # Flat module files
        self._write_app_urls(app_dir, app_name)
        self._write_app_permissions(app_dir, app_name)
        self._write_app_admin(app_dir, app_name)
        self._write_app_tasks(app_dir, app_name)

        validators_code = f'''"""Domain input validators for the {app_name} module."""
from rest_framework.exceptions import ValidationError


def validate_non_empty(value: str, field_name: str = "value") -> str:
    """Ensure a string value is not blank."""
    if not value or not value.strip():
        raise ValidationError({{field_name: f"{{field_name}} cannot be blank."}})
    return value.strip()
'''
        create_file(
            app_dir / "validators.py",
            validators_code,
            tracker=self.tracker,
            dry_run=self.config.dry_run,
            verbose=self.config.verbose,
        )

    @staticmethod
    def _domain_model_code(app_name: str, singular: str, class_name: str) -> str:
        return f'''"""
{class_name} domain model.

When you add or update models, run:
    python manage.py makemigrations {app_name}
    python manage.py migrate
"""
from django.db import models

from shared.utils.base_model import BaseModel


# class {class_name}(BaseModel):
#     """Starter {singular} entity."""
#
#     name = models.CharField(max_length=255)
#     is_active = models.BooleanField(default=True)
#
#     class Meta:
#         ordering = ["-created_at"]
#
#     def __str__(self):
#         return self.name
'''

    @staticmethod
    def _domain_serializer_code(app_name: str, singular: str, class_name: str) -> str:
        return f'''"""Serializers for the {app_name} module."""
from rest_framework import serializers

# from apps.{app_name}.models.{singular} import {class_name}


# class {class_name}Serializer(serializers.ModelSerializer):
#     class Meta:
#         model = {class_name}
#         fields = ["id", "name", "is_active", "created_at", "updated_at"]
#         read_only_fields = ["id", "created_at", "updated_at"]
'''

    @staticmethod
    def _domain_view_code(app_name: str, singular: str, class_name: str) -> str:
        return f'''"""API views for the {app_name} module."""
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView


class HealthCheckView(APIView):
    """Public health check endpoint for {app_name}."""

    permission_classes = []

    def get(self, request):
        return Response(
            {{"status": "healthy", "module": "{app_name}"}},
            status=status.HTTP_200_OK,
        )
'''

    @staticmethod
    def _domain_service_code(app_name: str, singular: str, class_name: str) -> str:
        return f'''"""Write-side business logic for the {app_name} module."""
# from apps.{app_name}.repositories.{singular}_repository import {class_name}Repository
# from infrastructure.messaging.events import DomainEvent, event_bus


# class {class_name}Service:
#     """Coordinates writes, business invariants, and domain events."""
#
#     @staticmethod
#     def create(**data):
#         instance = {class_name}Repository.create(**data)
#         event_bus.publish(DomainEvent(name="{singular}.created", payload={{"id": instance.pk}}))
#         return instance
'''

    @staticmethod
    def _domain_selector_code(app_name: str, singular: str, class_name: str) -> str:
        return f'''"""Read-side query selectors for the {app_name} module."""
# from apps.{app_name}.repositories.{singular}_repository import {class_name}Repository


# class {class_name}Selector:
#     """Public read interface exposed to views and other modules."""
#
#     @staticmethod
#     def list_active():
#         return {class_name}Repository.filter(is_active=True)
'''

    @staticmethod
    def _domain_repository_code(app_name: str, singular: str, class_name: str) -> str:
        return f'''"""ORM data access repository for the {app_name} module."""
from infrastructure.database.base import BaseRepository
# from apps.{app_name}.models.{singular} import {class_name}


# class {class_name}Repository(BaseRepository):
#     """Encapsulates persistence queries for {class_name}."""
#
#     model = {class_name}
'''

    @staticmethod
    def _domain_test_views_code(app_name: str, app_pascal: str) -> str:
        return f'''"""View tests for the {app_name} module."""
from rest_framework import status
from rest_framework.test import APIClient, APITestCase


class {app_pascal}HealthCheckTest(APITestCase):
    def setUp(self):
        self.client = APIClient()

    def test_health_check_returns_200(self):
        response = self.client.get("/api/v1/{app_name}/health/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["status"], "healthy")
'''

    # ── Shared & Infrastructure Packages ─────────────────────────

    def _create_shared_packages(self):
        """Create shared/ cross-cutting packages."""
        shared_dir = self.project_root / "shared"
        packages = {
            "exceptions": {
                "__init__.py": "from shared.exceptions.base import ApplicationError, ConflictError, NotFoundError, ServiceUnavailable, custom_exception_handler\n",
                "base.py": '''"""Shared exception hierarchy and DRF exception handler."""
from rest_framework import status
from rest_framework.exceptions import APIException
from rest_framework.views import exception_handler


class ApplicationError(APIException):
    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = "Application error."
    default_code = "application_error"


class NotFoundError(APIException):
    status_code = status.HTTP_404_NOT_FOUND
    default_detail = "Requested resource was not found."
    default_code = "not_found"


class ConflictError(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_detail = "A conflict occurred."
    default_code = "conflict"


class ServiceUnavailable(APIException):
    status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    default_detail = "Service temporarily unavailable."
    default_code = "service_unavailable"


def custom_exception_handler(exc, context):
    """Wrap standard DRF exception responses with consistent error metadata."""
    response = exception_handler(exc, context)
    if response is not None:
        response.data = {
            "error": {
                "status_code": response.status_code,
                "details": response.data,
            }
        }
    return response
''',
            },
            "middleware": {
                "__init__.py": "from shared.middleware.request_id import RequestIDMiddleware\n",
                "request_id.py": '''"""Attach an X-Request-ID correlation header to every request/response."""
import uuid


class RequestIDMiddleware:
    """Propagates incoming X-Request-ID or generates a new UUID."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex
        request.request_id = request_id
        response = self.get_response(request)
        response["X-Request-ID"] = request_id
        return response
''',
            },
            "pagination": {
                "__init__.py": "from shared.pagination.standard import StandardPagination\n",
                "standard.py": '''"""Shared pagination classes."""
from rest_framework.pagination import PageNumberPagination

from shared.constants.common import DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE


class StandardPagination(PageNumberPagination):
    page_size = DEFAULT_PAGE_SIZE
    page_size_query_param = "page_size"
    max_page_size = MAX_PAGE_SIZE
''',
            },
            "permissions": {
                "__init__.py": "from shared.permissions.common import IsAdminOrReadOnly, IsOwnerOrReadOnly\n",
                "common.py": '''"""Shared DRF permission classes."""
from rest_framework.permissions import SAFE_METHODS, BasePermission


class IsOwnerOrReadOnly(BasePermission):
    """Allow edits only by the resource owner."""

    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True
        return getattr(obj, "owner", None) == request.user


class IsAdminOrReadOnly(BasePermission):
    """Allow write access only to staff users."""

    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        return bool(request.user and request.user.is_staff)
''',
            },
            "utils": {
                "__init__.py": "from shared.utils.base_model import BaseModel\nfrom shared.utils.helpers import generate_unique_id\n",
                "base_model.py": '''"""Shared abstract base model with timestamps."""
from django.db import models


class BaseModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True
''',
                "helpers.py": '''"""Shared utility helpers."""
import uuid


def generate_unique_id() -> str:
    """Generate a short unique identifier."""
    return uuid.uuid4().hex[:12]
''',
            },
            "constants": {
                "__init__.py": "from shared.constants.common import DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE\n",
                "common.py": '''"""Project-wide constants."""
DEFAULT_PAGE_SIZE = 20
MAX_PAGE_SIZE = 100
''',
            },
        }
        self._write_package_map(shared_dir, packages)

    def _create_infrastructure_packages(self):
        """Create infrastructure/ technical adapter packages."""
        infra_dir = self.project_root / "infrastructure"
        packages = {
            "database": {
                "__init__.py": "from infrastructure.database.base import BaseRepository\n",
                "base.py": '''"""Base repository pattern for Django ORM persistence."""
from typing import Any


class BaseRepository:
    """Thin data-access wrapper so modules keep ORM details isolated."""

    model: Any = None

    @classmethod
    def get_by_id(cls, pk: Any):
        return cls.model.objects.filter(pk=pk).first()

    @classmethod
    def list_all(cls):
        return cls.model.objects.all()

    @classmethod
    def filter(cls, **kwargs):
        return cls.model.objects.filter(**kwargs)

    @classmethod
    def create(cls, **kwargs):
        return cls.model.objects.create(**kwargs)

    @classmethod
    def delete_by_id(cls, pk: Any) -> int:
        deleted, _ = cls.model.objects.filter(pk=pk).delete()
        return deleted
''',
            },
            "cache": {
                "__init__.py": "from infrastructure.cache.client import CacheService\n",
                "client.py": '''"""Cache adapter backed by Django cache (Redis when configured)."""
from typing import Any
from django.core.cache import cache


class CacheService:
    @staticmethod
    def get(key: str, default: Any = None) -> Any:
        return cache.get(key, default)

    @staticmethod
    def set(key: str, value: Any, timeout: int = 300) -> None:
        cache.set(key, value, timeout=timeout)

    @staticmethod
    def delete(key: str) -> None:
        cache.delete(key)
''',
            },
            "messaging": {
                "__init__.py": "from infrastructure.messaging.events import DomainEvent, EventBus, event_bus\n",
                "events.py": '''"""In-process domain event bus for decoupled inter-module communication."""
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any, Callable


@dataclass(frozen=True)
class DomainEvent:
    name: str
    payload: dict[str, Any] = field(default_factory=dict)


class EventBus:
    """Simple synchronous publish/subscribe dispatcher between domain modules."""

    def __init__(self):
        self._handlers: dict[str, list[Callable[[DomainEvent], None]]] = defaultdict(list)

    def subscribe(self, event_name: str, handler: Callable[[DomainEvent], None]) -> None:
        self._handlers[event_name].append(handler)

    def publish(self, event: DomainEvent) -> None:
        for handler in self._handlers.get(event.name, []):
            handler(event)


event_bus = EventBus()
''',
            },
            "storage": {
                "__init__.py": "from infrastructure.storage.base import StorageBackend\n",
                "base.py": '''"""Storage adapter abstraction (local media, S3, GCS, etc.)."""
from django.core.files.storage import default_storage


class StorageBackend:
    """Wrapper around Django's active storage backend."""

    @staticmethod
    def save(name: str, content) -> str:
        return default_storage.save(name, content)

    @staticmethod
    def url(name: str) -> str:
        return default_storage.url(name)

    @staticmethod
    def delete(name: str) -> None:
        default_storage.delete(name)
''',
            },
            "external_apis": {
                "__init__.py": "from infrastructure.external_apis.base_client import BaseAPIClient\n",
                "base_client.py": '''"""Base client interface for external third-party HTTP integrations."""
from typing import Any


class BaseAPIClient:
    """Extend this for payment gateways, email providers, webhooks, etc."""

    def __init__(self, base_url: str, timeout: int = 10):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def build_url(self, path: str) -> str:
        return f"{self.base_url}/{path.lstrip('/')}"

    def default_headers(self) -> dict[str, Any]:
        return {"Accept": "application/json"}
''',
            },
        }
        self._write_package_map(infra_dir, packages)

    def _create_root_tests(self):
        """Create project-level tests/integration and tests/e2e suites."""
        first_app = self.get_app_names()[0]
        packages = {
            "integration": {
                "__init__.py": "",
                "test_health.py": f'''"""Integration smoke tests across domain modules."""
from rest_framework import status
from rest_framework.test import APIClient, APITestCase


class ModuleHealthIntegrationTest(APITestCase):
    def setUp(self):
        self.client = APIClient()

    def test_primary_module_health(self):
        response = self.client.get("/api/v1/{first_app}/health/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
''',
            },
            "e2e": {
                "__init__.py": "",
                "test_api_flow.py": f'''"""End-to-end API flow tests."""
from rest_framework import status
from rest_framework.test import APIClient, APITestCase


class EndToEndFlowTest(APITestCase):
    def setUp(self):
        self.client = APIClient()

    def test_api_root_health(self):
        response = self.client.get("/api/v1/{first_app}/health/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
''',
            },
        }
        self._write_package_map(self.project_root / "tests", packages)

    def _create_scripts(self):
        """Create utility scripts under scripts/."""
        entrypoint = """#!/usr/bin/env bash
set -euo pipefail

python manage.py migrate --noinput
exec gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers 3
"""
        create_file(
            self.project_root / "scripts" / "entrypoint.sh",
            entrypoint,
            tracker=self.tracker,
            dry_run=self.config.dry_run,
            verbose=self.config.verbose,
        )

    def _write_package_map(self, root: Path, packages: dict[str, dict[str, str]]):
        """Write a mapping of {subpackage_name: {filename: content}}."""
        for pkg_name, files in packages.items():
            pkg_dir = root / pkg_name
            create_directory(pkg_dir, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)
            for filename, content in files.items():
                create_file(
                    pkg_dir / filename,
                    content,
                    tracker=self.tracker,
                    dry_run=self.config.dry_run,
                    verbose=self.config.verbose,
                )

    # ── Environment, Requirements, Docker, CI, README ────────────

    def _create_env_files(self):
        """Generate .env and .env.example (defaulting DJANGO_ENV=development)."""
        env_lines = [
            f"# Environment variables for {self.config.name}",
            f"# Generated by API Forger v{self._get_version()}",
            "",
            "SECRET_KEY=" + self.config.secret_key,
            "DEBUG=True",
            "ALLOWED_HOSTS=127.0.0.1,localhost",
            "DJANGO_ENV=development",
            "",
        ]
        example_lines = [
            f"# Environment variables for {self.config.name}",
            "# Copy this file to .env and update values",
            "",
            "SECRET_KEY=your-super-secret-key-change-me",
            "DEBUG=True",
            "ALLOWED_HOSTS=127.0.0.1,localhost",
            "DJANGO_ENV=development",
            "",
        ]

        if self.config.uses_postgres:
            env_lines.extend([
                f"DB_NAME={self.config.name}",
                "DB_USER=postgres",
                "DB_PASSWORD=postgres",
                "DB_HOST=localhost",
                "DB_PORT=5432",
                "",
            ])
            example_lines.extend([
                "DB_NAME=your_db_name",
                "DB_USER=your_db_user",
                "DB_PASSWORD=your_db_password",
                "DB_HOST=localhost",
                "DB_PORT=5432",
                "",
            ])

        if self.config.redis:
            redis_block = ["REDIS_URL=redis://localhost:6379/1", ""]
            env_lines.extend(redis_block)
            example_lines.extend(redis_block)

        if self.config.celery:
            celery_block = [
                "CELERY_BROKER_URL=redis://localhost:6379/0",
                "CELERY_RESULT_BACKEND=redis://localhost:6379/0",
                "",
            ]
            env_lines.extend(celery_block)
            example_lines.extend(celery_block)

        cors_block = ["CORS_ALLOWED_ORIGINS=http://localhost:3000,http://127.0.0.1:3000", ""]
        env_lines.extend(cors_block)
        example_lines.extend(cors_block)

        create_file(
            self.project_root / ".env",
            "\n".join(env_lines),
            tracker=self.tracker,
            dry_run=self.config.dry_run,
            verbose=self.config.verbose,
        )
        create_file(
            self.project_root / ".env.example",
            "\n".join(example_lines),
            tracker=self.tracker,
            dry_run=self.config.dry_run,
            verbose=self.config.verbose,
        )

    def _create_requirements(self):
        """Generate requirements/base.txt, development.txt, and production.txt."""
        req_dir = self.project_root / "requirements"
        split = self.config.get_split_requirements()

        for env_name, packages in split.items():
            content = (
                f"# {env_name.capitalize()} requirements for {self.config.name}\n"
                "# Generated by API Forger\n\n"
                + "\n".join(packages)
                + "\n"
            )
            create_file(
                req_dir / f"{env_name}.txt",
                content,
                tracker=self.tracker,
                dry_run=self.config.dry_run,
                verbose=self.config.verbose,
            )

    def _write_readme(self):
        """Generate a Modular Monolith project README."""
        modules_list = "\n".join(f"- `apps/{app}/` — `{app}` domain module" for app in self.get_app_names())
        content = f"""# {to_pascal_case(self.config.name)}

> Generated with API Forger — Modular Monolith Django REST Framework architecture.

## Domain Modules

{modules_list}

## Quick Start

```bash
python -m venv venv
source venv/bin/activate      # Linux/macOS
venv\\Scripts\\activate         # Windows

pip install -r requirements/development.txt
cp .env.example .env
python manage.py migrate
python manage.py runserver
```

## Project Structure

```text
{self.config.name}/
├── config/               # Settings (base, development, production, test), urls, wsgi, asgi
├── apps/                 # Isolated domain modules (models, serializers, views, services, selectors, repositories)
├── shared/               # Cross-cutting exceptions, middleware, pagination, permissions, utils, constants
├── infrastructure/       # Database BaseRepository, cache, messaging EventBus, storage, external_apis
├── tests/                # Project-level integration/ and e2e/ suites
├── scripts/              # Container/deployment scripts
├── requirements/         # base.txt, development.txt, production.txt
├── manage.py
├── .env
└── .env.example
```
"""
        create_file(
            self.project_root / "README.md",
            content,
            tracker=self.tracker,
            dry_run=self.config.dry_run,
            verbose=self.config.verbose,
        )
