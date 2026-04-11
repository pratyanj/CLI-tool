"""
Monorepo Services Generator (Phase 3 — Option B).

Generates all services in a single repository with:
  - services/     — one Django project per service
  - shared/       — common code shared across services
  - docker/       — per-service Dockerfiles
  - infra/        — infrastructure configs

The output structure looks like:
  <project_name>/
  ├── services/
  │   ├── users/
  │   │   ├── config/
  │   │   ├── apps/
  │   │   ├── manage.py
  │   │   └── ...
  │   └── orders/
  │       └── ...
  ├── shared/
  │   ├── __init__.py
  │   ├── utils.py
  │   ├── base_model.py
  │   └── auth_helpers.py
  ├── docker/
  │   ├── Dockerfile.users
  │   └── Dockerfile.orders
  ├── infra/
  │   └── nginx.conf
  ├── docker-compose.yml
  └── README.md

Best for: teams wanting shared code, single repo, simpler dev workflow.
"""

from __future__ import annotations

from pathlib import Path

from api_forge.generators.base import BaseGenerator
from api_forge.utils.file_ops import (
    FileTracker,
    create_directory,
    create_file,
    ensure_init_file,
)
from api_forge.utils.console import print_step, print_info
from api_forge.utils.naming import to_pascal_case


class MonorepoGenerator(BaseGenerator):
    """
    Generator for the monorepo microservices layout.

    All services live in one repository with a shared code package.
    """

    def get_app_names(self) -> list[str]:
        return self.config.services

    def generate(self) -> FileTracker:
        """Override the base pipeline for monorepo structure."""
        total = 6

        # Step 1: Prepare
        print_step(1, total, "Preparing monorepo root...")
        self._prepare_directory()

        # Step 2: Create shared package
        print_step(2, total, "Creating shared code package...")
        self._create_shared_package()

        # Step 3: Generate services
        print_step(3, total, f"Generating {len(self.config.services)} services...")
        services_dir = self.project_root / "services"
        create_directory(services_dir, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)

        for i, service_name in enumerate(self.config.services):
            print_info(f"  Service [{i+1}/{len(self.config.services)}]: {service_name}")
            self._generate_service(services_dir, service_name, i)

        # Step 4: Create infra directory
        print_step(4, total, "Creating infrastructure configs...")
        self._create_infra()

        # Step 5: Create root files
        print_step(5, total, "Creating root configuration files...")
        self._create_root_files()

        # Step 6: Apply features (Docker, CI)
        print_step(6, total, "Applying optional features...")
        self._apply_monorepo_features()

        return self.tracker

    def _create_shared_package(self):
        """Create the shared/ Python package for cross-service code."""
        shared_dir = self.project_root / "shared"
        create_directory(shared_dir, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)

        # __init__.py
        create_file(shared_dir / "__init__.py",
            '"""Shared code package for all services."""\n',
            tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)

        # Base model
        create_file(shared_dir / "base_model.py", '''"""
Shared base model for all services.

Usage in a service:
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))
    from shared.base_model import BaseModel
"""
from django.db import models


class BaseModel(models.Model):
    """Abstract base model with timestamps."""

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True
''', tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)

        # Utils
        create_file(shared_dir / "utils.py", '''"""
Shared utility functions for all services.
"""
import uuid
import hashlib


def generate_uid() -> str:
    """Generate a short unique ID."""
    return uuid.uuid4().hex[:12]


def hash_string(value: str) -> str:
    """Create a SHA256 hash of a string."""
    return hashlib.sha256(value.encode()).hexdigest()
''', tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)

        # Auth helpers
        create_file(shared_dir / "auth_helpers.py", '''"""
Shared authentication helpers.

These can be imported by any service that needs to validate
tokens or perform cross-service auth checks.
"""


def validate_service_token(token: str) -> bool:
    """
    Validate an inter-service authentication token.
    Implement your auth logic here (e.g., HMAC, JWT, etc.)
    """
    # TODO: Implement service-to-service auth
    return bool(token)


def get_service_headers(service_name: str) -> dict:
    """
    Get standard headers for inter-service HTTP calls.
    """
    return {
        "Content-Type": "application/json",
        "X-Service-Name": service_name,
    }
''', tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)

        # HTTP client for inter-service communication
        create_file(shared_dir / "service_client.py", '''"""
HTTP client for inter-service communication.

Usage:
    from shared.service_client import ServiceClient

    client = ServiceClient("users", base_url="http://localhost:8000")
    user = client.get("/api/v1/users/1/")
"""
import requests
from typing import Any


class ServiceClient:
    """Simple HTTP client for calling other services."""

    def __init__(self, service_name: str, base_url: str, timeout: int = 10):
        self.service_name = service_name
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def get(self, path: str, **kwargs) -> dict[str, Any]:
        """Make a GET request to the service."""
        response = requests.get(
            f"{self.base_url}{path}",
            timeout=self.timeout,
            **kwargs,
        )
        response.raise_for_status()
        return response.json()

    def post(self, path: str, data: dict | None = None, **kwargs) -> dict[str, Any]:
        """Make a POST request to the service."""
        response = requests.post(
            f"{self.base_url}{path}",
            json=data,
            timeout=self.timeout,
            **kwargs,
        )
        response.raise_for_status()
        return response.json()
''', tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)

        # setup.py so services can install shared as a package
        create_file(self.project_root / "setup.py", f'''"""
Setup file so services can install the shared package.

Usage from any service:
    pip install -e ../../    (from services/<service>/)
"""
from setuptools import setup, find_packages

setup(
    name="{self.config.name}-shared",
    version="0.1.0",
    packages=find_packages(include=["shared", "shared.*"]),
    install_requires=["django>=5.0", "requests>=2.31.0"],
)
''', tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)

    def _generate_service(self, services_dir: Path, service_name: str, port_offset: int):
        """Generate one service in the monorepo."""
        svc_dir = services_dir / service_name
        create_directory(svc_dir, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)

        # ── Project skeleton ──
        config_dir = svc_dir / "config"
        settings_dir = config_dir / "settings"
        apps_dir = svc_dir / "apps"

        for d in [config_dir, settings_dir, apps_dir]:
            create_directory(d, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)
            ensure_init_file(d, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)

        port = 8000 + port_offset

        # manage.py with shared path injection
        manage_content = f'''#!/usr/bin/env python
"""Django management script for {service_name} service."""
import os
import sys
from pathlib import Path


def main():
    # Add the monorepo root to sys.path so shared/ can be imported
    monorepo_root = str(Path(__file__).resolve().parent.parent.parent)
    if monorepo_root not in sys.path:
        sys.path.insert(0, monorepo_root)

    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed?"
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
'''
        create_file(svc_dir / "manage.py", manage_content, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)

        # Settings
        self._write_service_settings(settings_dir, service_name, port)

        # URLs
        self._write_service_urls(config_dir, service_name)

        # WSGI/ASGI
        for mod in ["wsgi", "asgi"]:
            content = f'import os\nfrom django.core.{mod} import get_{mod}_application\nos.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")\napplication = get_{mod}_application()\n'
            create_file(config_dir / f"{mod}.py", content, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)

        # App
        app_dir = apps_dir / service_name
        self._create_simple_app(app_dir, service_name)

        # Env files
        env = f"SECRET_KEY={self.config.secret_key}\nDEBUG=True\nALLOWED_HOSTS=127.0.0.1,localhost\nDJANGO_ENV=local\nSERVICE_PORT={port}\n"
        if self.config.uses_postgres:
            env += f"DB_NAME={service_name}_db\nDB_USER=postgres\nDB_PASSWORD=postgres\nDB_HOST=localhost\nDB_PORT=5432\n"
        create_file(svc_dir / ".env", env, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)

        # Requirements (include shared install)
        packages = self.config.get_requirements()
        packages.append("requests>=2.31.0")  # For inter-service communication
        content = f"# Requirements for {service_name} service\n\n" + "\n".join(sorted(set(packages))) + "\n\n# Install shared package: pip install -e ../../\n"
        create_file(svc_dir / "requirements.txt", content, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)

    def _write_service_settings(self, settings_dir: Path, service_name: str, port: int):
        """Write settings for a monorepo service."""
        init_content = 'import os\nenv = os.environ.get("DJANGO_ENV", "local")\nif env == "production":\n    from config.settings.production import *  # noqa\nelse:\n    from config.settings.local import *  # noqa\n'
        create_file(settings_dir / "__init__.py", init_content, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)

        installed_extra = ""
        if self.config.swagger:
            installed_extra += '    "drf_spectacular",\n'
        if self.config.uses_jwt:
            installed_extra += '    "rest_framework_simplejwt",\n'

        db_config = self._get_db_config(service_name)

        base_content = f'''"""Base settings for {service_name} service (monorepo)."""
from pathlib import Path
from decouple import config, Csv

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
{installed_extra}    "apps.{service_name}",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"
TEMPLATES = [{{
    "BACKEND": "django.template.backends.django.DjangoTemplates",
    "DIRS": [], "APP_DIRS": True,
    "OPTIONS": {{"context_processors": [
        "django.template.context_processors.debug",
        "django.template.context_processors.request",
        "django.contrib.auth.context_processors.auth",
        "django.contrib.messages.context_processors.messages",
    ]}},
}}]
WSGI_APPLICATION = "config.wsgi.application"
{db_config}
LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True
STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

REST_FRAMEWORK = {{
    'DEFAULT_PERMISSION_CLASSES': ['rest_framework.permissions.IsAuthenticated'],
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 20,
}}
CORS_ALLOW_ALL_ORIGINS = True
'''
        create_file(settings_dir / "base.py", base_content, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)
        create_file(settings_dir / "local.py", f'from config.settings.base import *  # noqa\nDEBUG = True\n', tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)
        create_file(settings_dir / "production.py", f'from config.settings.base import *  # noqa\nDEBUG = False\nSECURE_BROWSER_XSS_FILTER = True\nSESSION_COOKIE_SECURE = True\n', tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)

    def _get_db_config(self, service_name: str) -> str:
        if self.config.uses_postgres:
            return f'''DATABASES = {{"default": {{
    "ENGINE": "django.db.backends.postgresql",
    "NAME": config("DB_NAME", default="{service_name}_db"),
    "USER": config("DB_USER", default="postgres"),
    "PASSWORD": config("DB_PASSWORD", default="postgres"),
    "HOST": config("DB_HOST", default="localhost"),
    "PORT": config("DB_PORT", default="5432"),
}}}}'''
        return 'DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": BASE_DIR / "db.sqlite3"}}'

    def _write_service_urls(self, config_dir: Path, service_name: str):
        imports = ["from django.contrib import admin", "from django.urls import path, include"]
        patterns = [f'    path("admin/", admin.site.urls),', f'    path("api/v1/{service_name}/", include("apps.{service_name}.urls")),']

        if self.config.swagger:
            imports.append("from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView")
            patterns.extend(['    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),', '    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),'])

        content = f'{chr(10).join(imports)}\n\nurlpatterns = [\n{chr(10).join(patterns)}\n]\n'
        create_file(config_dir / "urls.py", content, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)

    def _create_infra(self):
        """Create infrastructure config files."""
        infra_dir = self.project_root / "infra"
        create_directory(infra_dir, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)

        # Nginx config
        upstream_blocks = []
        location_blocks = []
        for i, svc in enumerate(self.config.services):
            port = 8000 + i
            upstream_blocks.append(f"upstream {svc} {{\n    server {svc}:{port};\n}}")
            location_blocks.append(f"    location /api/v1/{svc}/ {{\n        proxy_pass http://{svc};\n        proxy_set_header Host $host;\n        proxy_set_header X-Real-IP $remote_addr;\n    }}")

        nginx = f"""# Nginx reverse proxy for {self.config.name} services
# This routes API requests to the correct service

{chr(10).join(upstream_blocks)}

server {{
    listen 80;
    server_name localhost;

{chr(10).join(location_blocks)}
}}
"""
        create_file(infra_dir / "nginx.conf", nginx, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)

    def _create_root_files(self):
        """Create root-level files."""
        service_list = "\n".join(f"- **{s}** — `services/{s}/` (port {8000+i})" for i, s in enumerate(self.config.services))

        readme = f"""# {to_pascal_case(self.config.name)} — Monorepo Microservices

> Generated with [API Forger](https://github.com/pratyush/api-forger) — Monorepo architecture.

## Project Structure

```
{self.config.name}/
├── services/       # Individual Django service projects
├── shared/         # Shared code (models, utils, auth helpers)
├── docker/         # Per-service Dockerfiles
├── infra/          # Infrastructure configs (nginx, etc.)
├── setup.py        # Install shared package
└── docker-compose.yml
```

## Services

{service_list}

## Quick Start

```bash
# Install shared package first
pip install -e .

# Then start each service
cd services/users
python -m venv venv && venv\\Scripts\\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver 8000
```

## Using Shared Code

From any service, you can import shared utilities:

```python
from shared.utils import generate_uid
from shared.base_model import BaseModel
from shared.service_client import ServiceClient
```

The `manage.py` in each service automatically adds the monorepo root
to `sys.path`, so shared imports work out of the box.
"""
        create_file(self.project_root / "README.md", readme, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)

        # Root .gitignore
        create_file(self.project_root / ".gitignore", """__pycache__/\n*.pyc\nvenv/\n.venv/\ndb.sqlite3\n.env\nstaticfiles/\n*.egg-info/\ndist/\nbuild/\n""",
            tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)

    def _apply_monorepo_features(self):
        """Apply Docker for monorepo."""
        if self.config.docker:
            self._generate_monorepo_docker()
        if self.config.github_actions:
            self._generate_github_actions()

    def _generate_monorepo_docker(self):
        """Generate Dockerfiles in docker/ dir + root compose."""
        docker_dir = self.project_root / "docker"
        create_directory(docker_dir, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)

        for svc in self.config.services:
            dockerfile = f"""FROM python:3.12-slim
WORKDIR /app
# Install shared package
COPY setup.py /monorepo/setup.py
COPY shared/ /monorepo/shared/
RUN pip install -e /monorepo/
# Install service requirements
COPY services/{svc}/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY services/{svc}/ .
EXPOSE 8000
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "3"]
"""
            create_file(docker_dir / f"Dockerfile.{svc}", dockerfile, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)

        # docker-compose.yml
        services_block = []
        for i, svc in enumerate(self.config.services):
            port = 8000 + i
            block = f"""  {svc}:
    build:
      context: .
      dockerfile: docker/{svc}/Dockerfile.{svc}
    ports:
      - '{port}:8000'
    env_file:
      - ./services/{svc}/.env"""
            services_block.append(block)

        if self.config.redis:
            services_block.append("  redis:\n    image: redis:7-alpine\n    ports:\n      - '6379:6379'")

        compose = f"version: '3.8'\n\nservices:\n{chr(10).join(services_block)}\n"
        create_file(self.project_root / "docker-compose.yml", compose, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)

    # Not used in our custom generate(), but required by ABC
    def create_apps(self) -> None:
        pass
