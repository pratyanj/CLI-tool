"""
Independent Services Generator (Phase 3 — Option A).

Generates one full standalone Django project per service.
Each service is completely independent with its own:
  config/, apps/, manage.py, .env, requirements.txt

The output structure looks like:
  <project_name>/
  ├── services/
  │   ├── users_service/
  │   │   ├── config/
  │   │   ├── apps/
  │   │   ├── manage.py
  │   │   ├── .env
  │   │   └── requirements.txt
  │   ├── orders_service/
  │   │   ├── ...
  │   └── payments_service/
  │       ├── ...
  ├── README.md
  └── docker-compose.yml  (if --docker)

Best for: large distributed systems, independent team deployments.
"""

from __future__ import annotations

from pathlib import Path

from api_forge.config import ProjectConfig
from api_forge.generators.base import BaseGenerator
from api_forge.utils.file_ops import (
    FileTracker,
    create_directory,
    create_file,
    ensure_init_file,
    remove_directory,
)
from api_forge.utils.console import print_step, print_info
from api_forge.utils.naming import to_pascal_case


class IndependentServicesGenerator(BaseGenerator):
    """
    Generator for independent microservices — one full Django project per service.

    Overrides the base pipeline because each service needs its own
    complete project skeleton (settings, urls, manage.py, etc.).
    """

    def get_app_names(self) -> list[str]:
        return self.config.services

    def generate(self) -> FileTracker:
        """
        Override the base pipeline: instead of one project with
        multiple apps, we create multiple standalone projects.
        """
        total = 5

        # Step 1: Prepare root directory
        print_step(1, total, "Preparing project root...")
        self._prepare_directory()

        # Step 2: Create services directory
        print_step(2, total, "Creating services directory...")
        services_dir = self.project_root / "services"
        create_directory(services_dir, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)

        # Step 3: Generate each service as a standalone project
        print_step(3, total, f"Generating {len(self.config.services)} independent services...")
        for i, service_name in enumerate(self.config.services):
            print_info(f"  Service [{i+1}/{len(self.config.services)}]: {service_name}")
            self._generate_service(services_dir, service_name, i)

        # Step 4: Generate root-level files
        print_step(4, total, "Creating root configuration files...")
        self._create_root_files()

        # Step 5: Apply optional features
        print_step(5, total, "Applying optional features...")
        self._apply_independent_features()

        return self.tracker

    def _generate_service(self, services_dir: Path, service_name: str, port_offset: int):
        """Generate a complete standalone Django project for one service."""
        svc_dir = services_dir / f"{service_name}_service"
        create_directory(svc_dir, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)

        # ── Project skeleton ──
        config_dir = svc_dir / "config"
        settings_dir = config_dir / "settings"
        apps_dir = svc_dir / "apps"

        for d in [config_dir, settings_dir, apps_dir]:
            create_directory(d, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)
            ensure_init_file(d, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)

        # ── manage.py ──
        manage_content = f'''#!/usr/bin/env python
"""Django management script for {service_name} service."""
import os
import sys


def main():
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed and "
            "available on your PYTHONPATH environment variable?"
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
'''
        create_file(svc_dir / "manage.py", manage_content, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)

        # ── Settings ──
        port = 8000 + port_offset
        self._write_service_settings(settings_dir, service_name, port)

        # ── URLs ──
        self._write_service_urls(config_dir, service_name)

        # ── WSGI / ASGI ──
        for module_type in ["wsgi", "asgi"]:
            content = f'''"""
{module_type.upper()} config for {service_name} service.
"""
import os
from django.core.{module_type} import get_{module_type}_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
application = get_{module_type}_application()
'''
            create_file(config_dir / f"{module_type}.py", content, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)

        # ── App (one app per service, named after the service) ──
        app_dir = apps_dir / service_name
        self._create_simple_app(app_dir, service_name)

        # ── Service-level env files ──
        self._write_service_env(svc_dir, service_name, port)

        # ── Service requirements ──
        packages = self.config.get_requirements()
        content = f"# Requirements for {service_name} service\n# Generated by API Forger\n\n" + "\n".join(packages) + "\n"
        create_file(svc_dir / "requirements.txt", content, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)

        # ── Service .gitignore ──
        gitignore = """__pycache__/\n*.pyc\n*.pyo\nvenv/\n.venv/\ndb.sqlite3\n.env\nstaticfiles/\n"""
        create_file(svc_dir / ".gitignore", gitignore, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)

        # ── Service README ──
        readme = f"""# {to_pascal_case(service_name)} Service

> Part of the {to_pascal_case(self.config.name)} platform.
> Generated with [API Forger](https://github.com/pratyush/api-forger).

## Quick Start

```bash
cd services/{service_name}_service
python -m venv venv
venv\\Scripts\\activate   # Windows
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver {port}
```

API will be available at `http://127.0.0.1:{port}/`.

## Endpoints

- `GET /api/v1/{service_name}/health/` — Health check
- `GET /admin/` — Django admin

## Inter-Service Communication

```python
# Example: calling another service
import requests

response = requests.get("http://localhost:8001/api/v1/orders/health/")
data = response.json()
```
"""
        create_file(svc_dir / "README.md", readme, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)

        # ── Celery config (if enabled) ──
        if self.config.celery:
            celery_content = f'''"""
Celery configuration for {service_name} service.
"""
import os
from celery import Celery

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

app = Celery("{service_name}")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()
'''
            create_file(config_dir / "celery.py", celery_content, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)

            celery_init = '''from config.celery import app as celery_app\n__all__ = ("celery_app",)\n'''
            create_file(config_dir / "__init__.py", celery_init, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)

    def _write_service_settings(self, settings_dir: Path, service_name: str, port: int):
        """Write settings files for a single service."""
        # __init__.py
        init_content = '''import os
env = os.environ.get("DJANGO_ENV", "local")
if env == "production":
    from config.settings.production import *  # noqa
else:
    from config.settings.local import *  # noqa
'''
        create_file(settings_dir / "__init__.py", init_content, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)

        # base.py
        db_config = self._get_service_db_config(service_name)
        installed_apps_extra = ""
        if self.config.swagger:
            installed_apps_extra += '    "drf_spectacular",\n'
        if self.config.uses_jwt:
            installed_apps_extra += '    "rest_framework_simplejwt",\n'

        rest_auth = ""
        if self.config.uses_jwt:
            rest_auth = """    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    ],\n"""

        schema_class = ""
        if self.config.swagger:
            schema_class = "    'DEFAULT_SCHEMA_CLASS': 'drf_spectacular.openapi.AutoSchema',\n"

        base_content = f'''"""
Base settings for {service_name} service.
"""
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
{installed_apps_extra}    "apps.{service_name}",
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

{db_config}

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

REST_FRAMEWORK = {{
    'DEFAULT_PERMISSION_CLASSES': ['rest_framework.permissions.IsAuthenticated'],
{rest_auth}{schema_class}    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 20,
}}

CORS_ALLOW_ALL_ORIGINS = config("CORS_ALLOW_ALL_ORIGINS", default=True, cast=bool)
'''
        create_file(settings_dir / "base.py", base_content, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)

        # local.py
        create_file(settings_dir / "local.py",
            f'"""Local settings for {service_name} service."""\nfrom config.settings.base import *  # noqa\nDEBUG = True\n',
            tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)

        # production.py
        create_file(settings_dir / "production.py",
            f'"""Production settings for {service_name} service."""\nfrom config.settings.base import *  # noqa\nDEBUG = False\nSECURE_BROWSER_XSS_FILTER = True\nSESSION_COOKIE_SECURE = True\nCSRF_COOKIE_SECURE = True\nX_FRAME_OPTIONS = "DENY"\n',
            tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)

    def _get_service_db_config(self, service_name: str) -> str:
        """Return database config for this service."""
        if self.config.uses_postgres:
            return f'''DATABASES = {{
    "default": {{
        "ENGINE": "django.db.backends.postgresql",
        "NAME": config("DB_NAME", default="{service_name}_db"),
        "USER": config("DB_USER", default="postgres"),
        "PASSWORD": config("DB_PASSWORD", default="postgres"),
        "HOST": config("DB_HOST", default="localhost"),
        "PORT": config("DB_PORT", default="5432"),
    }}
}}'''
        return '''DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}'''

    def _write_service_urls(self, config_dir: Path, service_name: str):
        """Write URL configuration for a service."""
        imports = ["from django.contrib import admin", "from django.urls import path, include"]
        patterns = [
            '    path("admin/", admin.site.urls),',
            f'    path("api/v1/{service_name}/", include("apps.{service_name}.urls")),',
        ]

        if self.config.swagger:
            imports.append("from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView, SpectacularRedocView")
            patterns.extend([
                '    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),',
                '    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),',
                '    path("api/redoc/", SpectacularRedocView.as_view(url_name="schema"), name="redoc"),',
            ])

        if self.config.uses_jwt:
            imports.append("from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView")
            patterns.extend([
                '    path("api/token/", TokenObtainPairView.as_view(), name="token_obtain_pair"),',
                '    path("api/token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),',
            ])

        content = f'''"""\nURL Configuration for {service_name} service.\n"""\n{chr(10).join(imports)}\n\nurlpatterns = [\n{chr(10).join(patterns)}\n]\n'''
        create_file(config_dir / "urls.py", content, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)

    def _write_service_env(self, svc_dir: Path, service_name: str, port: int):
        """Write .env and example.env for a service."""
        env_lines = [
            f"# {service_name} service environment",
            f"SECRET_KEY={self.config.secret_key}",
            "DEBUG=True",
            "ALLOWED_HOSTS=127.0.0.1,localhost",
            "DJANGO_ENV=local",
            f"SERVICE_PORT={port}",
        ]
        if self.config.uses_postgres:
            env_lines.extend([f"DB_NAME={service_name}_db", "DB_USER=postgres", "DB_PASSWORD=postgres", "DB_HOST=localhost", "DB_PORT=5432"])
        if self.config.redis:
            env_lines.append("REDIS_URL=redis://localhost:6379/1")

        create_file(svc_dir / ".env", "\n".join(env_lines) + "\n", tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)
        create_file(svc_dir / "example.env", "\n".join(env_lines).replace(self.config.secret_key, "change-me") + "\n",
                     tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)

    def _create_root_files(self):
        """Create root-level files for the multi-service project."""
        # Root README
        service_list = "\n".join(f"- **{s}** — `services/{s}_service/` (port {8000+i})" for i, s in enumerate(self.config.services))
        readme = f"""# {to_pascal_case(self.config.name)} — Microservices Platform

> Generated with [API Forger](https://github.com/pratyush/api-forger) — Independent services architecture.

## Services

{service_list}

## Quick Start

Each service is a standalone Django project. Start each one independently:

```bash
# Terminal 1
cd services/users_service
python -m venv venv && venv\\Scripts\\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver 8000

# Terminal 2
cd services/orders_service
python -m venv venv && venv\\Scripts\\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver 8001
```

## Architecture

Each service:
- Has its own database (SQLite by default, PostgreSQL configurable)
- Runs on a different port
- Can be deployed independently
- Communicates with other services via HTTP/REST
"""
        create_file(self.project_root / "README.md", readme, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)

    def _apply_independent_features(self):
        """Apply Docker and CI for independent services."""
        if self.config.docker:
            self._generate_independent_docker()
        if self.config.github_actions:
            self._generate_github_actions()

    def _generate_independent_docker(self):
        """Generate Docker files for each service + root compose."""
        # Per-service Dockerfiles
        for svc in self.config.services:
            svc_dir = self.project_root / "services" / f"{svc}_service"
            dockerfile = f"""FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
RUN python manage.py collectstatic --noinput 2>/dev/null || true
EXPOSE 8000
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "3"]
"""
            create_file(svc_dir / "Dockerfile", dockerfile, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)

        # Root docker-compose.yml
        services_block = []
        for i, svc in enumerate(self.config.services):
            port = 8000 + i
            svc_block = f"""  {svc}:
    build: ./services/{svc}_service
    ports:
      - '{port}:8000'
    env_file:
      - ./services/{svc}_service/.env
    volumes:
      - ./services/{svc}_service:/app"""
            if self.config.uses_postgres:
                svc_block += f"\n    depends_on:\n      - {svc}_db"
            services_block.append(svc_block)

        if self.config.uses_postgres:
            for svc in self.config.services:
                services_block.append(f"""  {svc}_db:
    image: postgres:16-alpine
    environment:
      POSTGRES_DB: {svc}_db
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: postgres
    volumes:
      - {svc}_pgdata:/var/lib/postgresql/data""")

        if self.config.redis:
            services_block.append("  redis:\n    image: redis:7-alpine\n    ports:\n      - '6379:6379'")

        volumes = ""
        if self.config.uses_postgres:
            vol_lines = [f"  {svc}_pgdata:" for svc in self.config.services]
            volumes = "\nvolumes:\n" + "\n".join(vol_lines)

        compose = f"""version: '3.8'

services:
{chr(10).join(services_block)}
{volumes}
"""
        create_file(self.project_root / "docker-compose.yml", compose, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)

    # Use parent class create_apps for compatibility, but it's not called in our custom generate()
    def create_apps(self) -> None:
        pass
