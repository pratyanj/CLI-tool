"""
Abstract base generator.

All concrete generators (DRF simple/layered/feature-based,
microservices independent/monorepo) extend this class.

The base class provides:
 - A standard generation pipeline with hooks
 - Common file generation (manage.py, settings, .env, etc.)
 - File tracking for summary output
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

from api_forge.config import ProjectConfig
from api_forge.utils.console import print_step, print_success, print_info
from api_forge.utils.file_ops import (
    FileTracker,
    create_directory,
    create_file,
    ensure_init_file,
    remove_directory,
    render_template,
)
from api_forge.utils.naming import to_pascal_case, to_snake_case


class BaseGenerator(ABC):
    """
    Abstract base class for all project generators.

    Subclasses must implement:
     - create_apps(): Generate app-specific directories and files
     - get_total_steps(): Return total number of generation steps (for progress)

    The `generate()` method orchestrates the full pipeline:
     1. Prepare output directory
     2. Create project root structure
     3. Generate config/ (settings, urls, wsgi, asgi)
     4. Generate apps (delegated to subclass)
     5. Generate environment files
     6. Generate requirements.txt
     7. Generate support files (.gitignore, README, etc.)
     8. Apply optional features (Docker, Celery, etc.)
     9. Post-generation validation
    """

    TOTAL_BASE_STEPS = 7

    def __init__(self, config: ProjectConfig):
        self.config = config
        self.tracker = FileTracker()
        self.project_root: Path = config.project_dir

    # ── Abstract Methods ─────────────────────────────────────────

    @abstractmethod
    def create_apps(self) -> None:
        """Create app directories and files. Implemented by subclass."""
        ...

    @abstractmethod
    def get_app_names(self) -> list[str]:
        """Return the list of app names this generator will create."""
        ...

    # ── Main Pipeline ────────────────────────────────────────────

    def generate(self) -> FileTracker:
        """
        Execute the full generation pipeline.
        Returns the FileTracker with all created files.
        """
        total = self.TOTAL_BASE_STEPS

        # Step 1: Prepare directory
        print_step(1, total, "Preparing project directory...")
        self._prepare_directory()

        # Step 2: Create project skeleton
        print_step(2, total, "Creating project skeleton...")
        self._create_project_skeleton()

        # Step 3: Generate config/
        print_step(3, total, "Generating configuration files...")
        self._create_config()

        # Step 4: Generate apps
        print_step(4, total, "Generating application structure...")
        self.create_apps()

        # Step 5: Generate env files
        print_step(5, total, "Creating environment files...")
        self._create_env_files()

        # Step 6: Generate requirements & support files
        print_step(6, total, "Writing requirements and support files...")
        self._create_requirements()
        self._create_support_files()

        # Step 7: Apply optional features
        print_step(7, total, "Applying optional features...")
        self._apply_features()

        return self.tracker

    # ── Directory Preparation ────────────────────────────────────

    def _prepare_directory(self):
        """Prepare the output directory, handling overwrites."""
        if self.project_root.exists():
            if self.config.overwrite:
                if not self.config.dry_run:
                    remove_directory(self.project_root)
                print_info(f"Removed existing directory: {self.project_root}")
            # If not overwrite, validator already caught this

        create_directory(
            self.project_root,
            tracker=self.tracker,
            dry_run=self.config.dry_run,
            verbose=self.config.verbose,
        )

    # ── Project Skeleton ─────────────────────────────────────────

    def _create_project_skeleton(self):
        """Create the base project directories."""
        dirs = [
            self.project_root / "config",
            self.project_root / "config" / "settings",
            self.project_root / "apps",
        ]

        for d in dirs:
            create_directory(d, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)

        # Ensure __init__.py in key packages
        for d in [self.project_root / "config", self.project_root / "config" / "settings", self.project_root / "apps"]:
            ensure_init_file(d, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)

    # ── Config Generation ────────────────────────────────────────

    def _create_config(self):
        """Generate all config/ files: settings, urls, wsgi, asgi, manage.py."""
        ctx = self._build_template_context()

        # manage.py (at project root)
        self._write_manage_py(ctx)

        # Settings
        self._write_settings(ctx)

        # URLs
        self._write_urls(ctx)

        # WSGI & ASGI
        self._write_wsgi_asgi(ctx)

    def _build_template_context(self) -> dict:
        """Build the Jinja2 template context from the config."""
        return {
            "project_name": self.config.name,
            "project_class_name": to_pascal_case(self.config.name),
            "secret_key": self.config.secret_key,
            "app_names": self.get_app_names(),
            "auth_type": self.config.auth.value,
            "uses_jwt": self.config.uses_jwt,
            "uses_session_auth": self.config.uses_session_auth,
            "database_type": self.config.database.value,
            "uses_postgres": self.config.uses_postgres,
            "docker": self.config.docker,
            "swagger": self.config.swagger,
            "celery": self.config.celery,
            "redis": self.config.redis,
            "github_actions": self.config.github_actions,
            "is_microservices": self.config.is_microservices,
            "services": self.config.services,
            "monorepo": self.config.monorepo,
        }

    def _write_manage_py(self, ctx: dict):
        """Generate manage.py at the project root."""
        content = f'''#!/usr/bin/env python
"""Django management script for {self.config.name}."""
import os
import sys


def main():
    """Run administrative tasks."""
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed and "
            "available on your PYTHONPATH environment variable? Did you "
            "forget to activate a virtual environment?"
        ) from exc

    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
'''
        create_file(
            self.project_root / "manage.py",
            content,
            tracker=self.tracker,
            dry_run=self.config.dry_run,
            verbose=self.config.verbose,
        )

    def _write_settings(self, ctx: dict):
        """Generate the split settings files."""
        settings_dir = self.project_root / "config" / "settings"

        # ── __init__.py ──
        init_content = '''"""
Django settings package.

Imports from environment-specific modules.
Set DJANGO_ENV=production for production settings.
"""
import os

env = os.environ.get("DJANGO_ENV", "local")

if env == "production":
    from config.settings.production import *  # noqa: F401, F403
else:
    from config.settings.local import *  # noqa: F401, F403
'''
        create_file(
            settings_dir / "__init__.py",
            init_content,
            tracker=self.tracker,
            dry_run=self.config.dry_run,
            verbose=self.config.verbose,
        )

        # ── base.py ──
        installed_apps_entries = self._build_installed_apps(ctx)
        middleware_entries = self._build_middleware(ctx)
        rest_framework_config = self._build_rest_framework_config(ctx)

        base_content = f'''"""
Base settings for {self.config.name}.

These settings are shared across all environments.
For environment-specific settings, see local.py and production.py.
"""
import os
from pathlib import Path

from decouple import config, Csv

# Build paths inside the project like this: BASE_DIR / "subdir".
BASE_DIR = Path(__file__).resolve().parent.parent.parent


# ──────────────────────────────────────────────────────────────────
# Security
# ──────────────────────────────────────────────────────────────────

SECRET_KEY = config("SECRET_KEY", default="{self.config.secret_key}")

DEBUG = config("DEBUG", default=True, cast=bool)

ALLOWED_HOSTS = config("ALLOWED_HOSTS", default="127.0.0.1,localhost", cast=Csv())


# ──────────────────────────────────────────────────────────────────
# Application Definition
# ──────────────────────────────────────────────────────────────────

INSTALLED_APPS = [
    # Django built-in
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",

    # Third-party
    "rest_framework",
    "corsheaders",
{installed_apps_entries}
    # Local apps
{self._format_local_apps(ctx)}]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
{middleware_entries}    "django.contrib.sessions.middleware.SessionMiddleware",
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


# ──────────────────────────────────────────────────────────────────
# Database
# ──────────────────────────────────────────────────────────────────

{self._build_database_config(ctx)}


# ──────────────────────────────────────────────────────────────────
# Password Validation
# ──────────────────────────────────────────────────────────────────

AUTH_PASSWORD_VALIDATORS = [
    {{"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"}},
    {{"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"}},
    {{"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"}},
    {{"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"}},
]


# ──────────────────────────────────────────────────────────────────
# Internationalization
# ──────────────────────────────────────────────────────────────────

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True


# ──────────────────────────────────────────────────────────────────
# Static Files
# ──────────────────────────────────────────────────────────────────

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"


# ──────────────────────────────────────────────────────────────────
# Default Primary Key Field Type
# ──────────────────────────────────────────────────────────────────

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"


# ──────────────────────────────────────────────────────────────────
# Django REST Framework
# ──────────────────────────────────────────────────────────────────

{rest_framework_config}

# ──────────────────────────────────────────────────────────────────
# CORS Configuration
# ──────────────────────────────────────────────────────────────────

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

        # ── local.py ──
        local_content = f'''"""
Local development settings for {self.config.name}.

These settings are for local development only.
DO NOT use these settings in production.
"""
from config.settings.base import *  # noqa: F401, F403

DEBUG = True

# Use console email backend for development
EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"

# CORS — Allow all origins in development
CORS_ALLOW_ALL_ORIGINS = True
'''
        create_file(
            settings_dir / "local.py",
            local_content,
            tracker=self.tracker,
            dry_run=self.config.dry_run,
            verbose=self.config.verbose,
        )

        # ── production.py ──
        production_content = f'''"""
Production settings for {self.config.name}.

Security-hardened settings for production deployment.
"""
from config.settings.base import *  # noqa: F401, F403

DEBUG = False

# Security settings
SECURE_BROWSER_XSS_FILTER = True
SECURE_CONTENT_TYPE_NOSNIFF = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
X_FRAME_OPTIONS = "DENY"
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True

# You should set ALLOWED_HOSTS in your .env for production
# ALLOWED_HOSTS = config("ALLOWED_HOSTS", cast=Csv())
'''
        create_file(
            settings_dir / "production.py",
            production_content,
            tracker=self.tracker,
            dry_run=self.config.dry_run,
            verbose=self.config.verbose,
        )

    def _build_installed_apps(self, ctx: dict) -> str:
        """Build third-party INSTALLED_APPS entries."""
        apps = []
        if ctx["swagger"]:
            apps.append('    "drf_spectacular",')
        if ctx["uses_jwt"]:
            apps.append('    "rest_framework_simplejwt",')
        if ctx["celery"]:
            apps.append('    "django_celery_results",  # Optional: store task results')

        return "\n".join(apps) + "\n" if apps else ""

    def _build_middleware(self, ctx: dict) -> str:
        """Build additional middleware entries."""
        entries = []
        # Whitenoise for static files in Docker deployments
        if ctx["docker"]:
            entries.append('    "whitenoise.middleware.WhiteNoiseMiddleware",')
        return "\n".join(entries) + "\n" if entries else ""

    def _format_local_apps(self, ctx: dict) -> str:
        """Format local app entries for INSTALLED_APPS."""
        apps = ctx["app_names"]
        lines = [f'    "apps.{app}",' for app in apps]
        return "\n".join(lines) + "\n"

    def _build_database_config(self, ctx: dict) -> str:
        """Generate DATABASES configuration."""
        if ctx["uses_postgres"]:
            return '''DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": config("DB_NAME", default="''' + ctx["project_name"] + '''"),
        "USER": config("DB_USER", default="postgres"),
        "PASSWORD": config("DB_PASSWORD", default="postgres"),
        "HOST": config("DB_HOST", default="localhost"),
        "PORT": config("DB_PORT", default="5432"),
    }
}'''
        else:
            return '''DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}'''

    def _build_rest_framework_config(self, ctx: dict) -> str:
        """Generate REST_FRAMEWORK configuration."""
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
{auth_block}{schema_block}    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 20,
}}"""

    def _build_celery_config(self, ctx: dict) -> str:
        """Generate Celery configuration block."""
        if not ctx["celery"]:
            return ""
        return f'''

# ──────────────────────────────────────────────────────────────────
# Celery Configuration
# ──────────────────────────────────────────────────────────────────

CELERY_BROKER_URL = config("CELERY_BROKER_URL", default="redis://localhost:6379/0")
CELERY_RESULT_BACKEND = config("CELERY_RESULT_BACKEND", default="redis://localhost:6379/0")
CELERY_ACCEPT_CONTENT = ["json"]
CELERY_TASK_SERIALIZER = "json"
CELERY_RESULT_SERIALIZER = "json"
CELERY_TIMEZONE = TIME_ZONE
'''

    def _build_redis_config(self, ctx: dict) -> str:
        """Generate Redis/cache configuration block."""
        if not ctx["redis"]:
            return ""
        return '''

# ──────────────────────────────────────────────────────────────────
# Cache Configuration (Redis)
# ──────────────────────────────────────────────────────────────────

CACHES = {
    "default": {
        "BACKEND": "django_redis.cache.RedisCache",
        "LOCATION": config("REDIS_URL", default="redis://localhost:6379/1"),
        "OPTIONS": {
            "CLIENT_CLASS": "django_redis.client.DefaultClient",
        },
    }
}
'''

    def _build_swagger_config(self, ctx: dict) -> str:
        """Generate drf-spectacular configuration block."""
        if not ctx["swagger"]:
            return ""
        return f'''

# ──────────────────────────────────────────────────────────────────
# drf-spectacular (Swagger / OpenAPI)
# ──────────────────────────────────────────────────────────────────

SPECTACULAR_SETTINGS = {{
    "TITLE": "{to_pascal_case(ctx['project_name'])} API",
    "DESCRIPTION": "API documentation for {ctx['project_name']}",
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
}}
'''

    def _write_urls(self, ctx: dict):
        """Generate config/urls.py."""
        url_imports = ["from django.contrib import admin", "from django.urls import path, include"]

        url_patterns = [
            '    path("admin/", admin.site.urls),',
        ]

        # App URLs
        for app_name in ctx["app_names"]:
            url_patterns.append(
                f'    path("api/v1/{app_name}/", include("apps.{app_name}.urls")),'
            )

        # Swagger URLs
        swagger_block = ""
        if ctx["swagger"]:
            url_imports.append("from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView, SpectacularRedocView")
            url_patterns.extend([
                '    # API Documentation',
                '    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),',
                '    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),',
                '    path("api/redoc/", SpectacularRedocView.as_view(url_name="schema"), name="redoc"),',
            ])

        # JWT URLs
        if ctx["uses_jwt"]:
            url_imports.append("from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView, TokenVerifyView")
            url_patterns.extend([
                '    # JWT Authentication',
                '    path("api/token/", TokenObtainPairView.as_view(), name="token_obtain_pair"),',
                '    path("api/token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),',
                '    path("api/token/verify/", TokenVerifyView.as_view(), name="token_verify"),',
            ])

        imports_str = "\n".join(url_imports)
        patterns_str = "\n".join(url_patterns)

        content = f'''"""
URL Configuration for {self.config.name}.

API endpoints are versioned under /api/v1/.
"""
{imports_str}

urlpatterns = [
{patterns_str}
]
'''
        create_file(
            self.project_root / "config" / "urls.py",
            content,
            tracker=self.tracker,
            dry_run=self.config.dry_run,
            verbose=self.config.verbose,
        )

    def _write_wsgi_asgi(self, ctx: dict):
        """Generate WSGI and ASGI config files."""
        wsgi = f'''"""
WSGI config for {self.config.name}.
"""
import os
from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
application = get_wsgi_application()
'''
        asgi = f'''"""
ASGI config for {self.config.name}.
"""
import os
from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
application = get_asgi_application()
'''
        create_file(
            self.project_root / "config" / "wsgi.py", wsgi,
            tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose,
        )
        create_file(
            self.project_root / "config" / "asgi.py", asgi,
            tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose,
        )

        # Celery config
        if ctx["celery"]:
            celery_content = f'''"""
Celery configuration for {self.config.name}.
"""
import os
from celery import Celery

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

app = Celery("{self.config.name}")
app.config_from_object("django.conf:settings", namespace="CELERY")

# Auto-discover tasks from all installed apps
app.autodiscover_tasks()


@app.task(bind=True, ignore_result=True)
def debug_task(self):
    """A debug task to verify Celery is working."""
    print(f"Request: {{self.request!r}}")
'''
            create_file(
                self.project_root / "config" / "celery.py", celery_content,
                tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose,
            )

            # Update config/__init__.py to load celery
            celery_init = '''"""
Config package.

Loads the Celery app on Django startup.
"""
from config.celery import app as celery_app

__all__ = ("celery_app",)
'''
            create_file(
                self.project_root / "config" / "__init__.py", celery_init,
                tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose,
            )

    # ── Environment Files ────────────────────────────────────────

    def _create_env_files(self):
        """Generate .env and example.env files."""
        env_lines = [
            f"# Environment variables for {self.config.name}",
            f"# Generated by API Forger v{self._get_version()}",
            "",
            "# Django",
            f"SECRET_KEY={self.config.secret_key}",
            "DEBUG=True",
            "ALLOWED_HOSTS=127.0.0.1,localhost",
            "DJANGO_ENV=local",
            "",
        ]

        example_lines = [
            f"# Environment variables for {self.config.name}",
            "# Copy this file to .env and update the values",
            "",
            "# Django",
            "SECRET_KEY=your-super-secret-key-change-me",
            "DEBUG=True",
            "ALLOWED_HOSTS=127.0.0.1,localhost",
            "DJANGO_ENV=local",
            "",
        ]

        if self.config.uses_postgres:
            db_block = [
                "# Database (PostgreSQL)",
                f"DB_NAME={self.config.name}",
                "DB_USER=postgres",
                "DB_PASSWORD=postgres",
                "DB_HOST=localhost",
                "DB_PORT=5432",
                "",
            ]
            env_lines.extend(db_block)

            example_db = [
                "# Database (PostgreSQL)",
                "DB_NAME=your_db_name",
                "DB_USER=your_db_user",
                "DB_PASSWORD=your_db_password",
                "DB_HOST=localhost",
                "DB_PORT=5432",
                "",
            ]
            example_lines.extend(example_db)

        if self.config.redis:
            redis_block = [
                "# Redis",
                "REDIS_URL=redis://localhost:6379/1",
                "",
            ]
            env_lines.extend(redis_block)
            example_lines.extend(redis_block)

        if self.config.celery:
            celery_block = [
                "# Celery",
                "CELERY_BROKER_URL=redis://localhost:6379/0",
                "CELERY_RESULT_BACKEND=redis://localhost:6379/0",
                "",
            ]
            env_lines.extend(celery_block)
            example_lines.extend(celery_block)

        cors_block = [
            "# CORS",
            "CORS_ALLOWED_ORIGINS=http://localhost:3000,http://127.0.0.1:3000",
            "",
        ]
        env_lines.extend(cors_block)
        example_lines.extend(cors_block)

        create_file(
            self.project_root / ".env",
            "\n".join(env_lines),
            tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose,
        )
        create_file(
            self.project_root / "example.env",
            "\n".join(example_lines),
            tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose,
        )

    # ── Requirements ─────────────────────────────────────────────

    def _create_requirements(self):
        """Generate requirements.txt."""
        packages = self.config.get_requirements()
        header = f"# Requirements for {self.config.name}\n# Generated by API Forger\n\n"
        content = header + "\n".join(packages) + "\n"

        create_file(
            self.project_root / "requirements.txt",
            content,
            tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose,
        )

    # ── Support Files ────────────────────────────────────────────

    def _create_support_files(self):
        """Generate .gitignore, README.md, etc."""
        self._write_gitignore()
        self._write_readme()

    def _write_gitignore(self):
        """Generate a comprehensive .gitignore."""
        content = """# Python
__pycache__/
*.py[cod]
*$py.class
*.so
*.egg-info/
dist/
build/
eggs/
*.egg

# Virtual Environment
venv/
.venv/
env/
ENV/

# Django
*.log
db.sqlite3
db.sqlite3-journal
/staticfiles/
/media/

# Environment
.env
*.env.local

# IDE
.vscode/
.idea/
*.swp
*.swo
*~
.DS_Store
Thumbs.db

# Docker
docker-compose.override.yml

# Testing
htmlcov/
.tox/
.coverage
.coverage.*
.cache
.pytest_cache/
nosetests.xml
coverage.xml
*.cover

# Distribution
*.tar.gz
*.whl

# Celery
celerybeat-schedule
celerybeat.pid
"""
        create_file(
            self.project_root / ".gitignore",
            content,
            tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose,
        )

    def _write_readme(self):
        """Generate a project-specific README.md."""
        features = []
        if self.config.swagger:
            features.append("- **API Documentation**: Swagger UI at `/api/docs/` and ReDoc at `/api/redoc/`")
        if self.config.uses_jwt:
            features.append("- **JWT Authentication**: Token-based auth at `/api/token/`")
        if self.config.celery:
            features.append("- **Background Tasks**: Celery with Redis broker")
        if self.config.redis:
            features.append("- **Caching**: Redis-backed cache")
        if self.config.docker:
            features.append("- **Docker**: Ready-to-use Docker Compose setup")

        features_section = "\n".join(features) if features else "- Standard DRF project setup"

        docker_section = ""
        if self.config.docker:
            docker_section = """
## 🐳 Docker Quick Start

```bash
docker-compose up --build
```

The API will be available at `http://localhost:8000`.
"""

        content = f"""# {to_pascal_case(self.config.name)}

> Generated with [API Forger](https://github.com/pratyush/api-forger) — Production-ready Django REST Framework project generator.

## ✨ Features

{features_section}

## 🚀 Quick Start

### 1. Set up virtual environment

```bash
python -m venv venv
source venv/bin/activate    # Linux/macOS
venv\\Scripts\\activate       # Windows
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure environment

```bash
cp example.env .env
# Edit .env with your settings
```

### 4. Run migrations

```bash
python manage.py migrate
```

### 5. Create superuser (optional)

```bash
python manage.py createsuperuser
```

### 6. Start development server

```bash
python manage.py runserver
```

The API will be available at `http://127.0.0.1:8000/`.
{docker_section}
## 📁 Project Structure

```
{self.config.name}/
├── config/           # Project configuration (settings, urls, wsgi)
│   ├── settings/     # Split settings (base, local, production)
│   ├── urls.py       # Root URL configuration
│   └── wsgi.py       # WSGI entry point
├── apps/             # Django applications
├── manage.py         # Django management script
├── requirements.txt  # Python dependencies
├── .env              # Environment variables (DO NOT commit)
└── example.env       # Environment variable template
```

## 🗄️ Database Migrations

When you create or modify models, always run:

```bash
python manage.py makemigrations
python manage.py migrate
```

> **Note:** The generated project includes commented-out example models.
> Uncomment and modify them to match your business requirements,
> then run the migration commands above.

## 📝 License

This project is proprietary. All rights reserved.
"""
        create_file(
            self.project_root / "README.md",
            content,
            tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose,
        )

    # ── Optional Features ────────────────────────────────────────

    def _apply_features(self):
        """Apply optional features (Docker, GitHub Actions, Makefile, Deployment, Model Templates)."""
        if self.config.docker:
            self._generate_docker()
        if self.config.github_actions:
            self._generate_github_actions()

        # Always generate Makefile — universally useful
        self._generate_makefile()

        # Deployment configs
        if self.config.deploy != "none":
            self._generate_deployment()

        # Pre-built model templates
        if self.config.models:
            self._generate_model_templates()

    def _generate_makefile(self):
        """Generate Makefile with dev commands."""
        from api_forge.features.makefile import MakefileGenerator
        MakefileGenerator(self.config, self.tracker, self.project_root).generate()

    def _generate_deployment(self):
        """Generate deployment configs for the selected platform."""
        from api_forge.features.deployment import DeploymentGenerator
        DeploymentGenerator(self.config, self.tracker, self.project_root).generate()

    def _generate_model_templates(self):
        """Generate pre-built model templates."""
        from api_forge.features.model_templates import ModelTemplateGenerator
        ModelTemplateGenerator(self.config, self.tracker, self.project_root).generate(self.config.models)

    def _generate_docker(self):
        """Generate Dockerfile and docker-compose.yml."""
        if self.config.is_modular_monolith:
            req_copy = "COPY requirements/ ./requirements/"
            req_install = "requirements/production.txt"
        else:
            req_copy = "COPY requirements.txt ."
            req_install = "requirements.txt"

        dockerfile = f"""# ── Stage 1: Build ─────────────────────────────────────────
FROM python:3.12-slim as builder

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \\
    build-essential \\
    && rm -rf /var/lib/apt/lists/*

{req_copy}
RUN pip install --no-cache-dir --prefix=/install -r {req_install}


# ── Stage 2: Runtime ──────────────────────────────────────
FROM python:3.12-slim

# Create non-root user
RUN groupadd --gid 1000 appuser && \\
    useradd --uid 1000 --gid appuser --create-home appuser

WORKDIR /app

# Copy installed packages from builder
COPY --from=builder /install /usr/local

# Copy project files
COPY . .

# Collect static files
RUN python manage.py collectstatic --noinput 2>/dev/null || true

# Switch to non-root user
USER appuser

EXPOSE 8000

CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "3"]
"""
        create_file(
            self.project_root / "Dockerfile", dockerfile,
            tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose,
        )

        # docker-compose.yml
        services = ["  web:\n    build: .\n    ports:\n      - '8000:8000'\n    env_file:\n      - .env"]
        services[0] += "\n    volumes:\n      - .:/app"

        if self.config.uses_postgres:
            services[0] += "\n    depends_on:\n      - db"
            services.append(
                "  db:\n    image: postgres:16-alpine\n    environment:\n"
                f"      POSTGRES_DB: {self.config.name}\n"
                "      POSTGRES_USER: postgres\n"
                "      POSTGRES_PASSWORD: postgres\n"
                "    ports:\n      - '5432:5432'\n"
                "    volumes:\n      - postgres_data:/var/lib/postgresql/data"
            )

        if self.config.redis:
            services[0] += "\n    depends_on:\n      - redis" if not self.config.uses_postgres else ""
            if self.config.uses_postgres:
                # Already has depends_on, just need to add redis
                services[0] += "\n      - redis"
            services.append(
                "  redis:\n    image: redis:7-alpine\n    ports:\n      - '6379:6379'"
            )

        if self.config.celery:
            worker = (
                "  celery_worker:\n    build: .\n"
                f'    command: celery -A config worker --loglevel=info\n'
                "    env_file:\n      - .env\n"
                "    depends_on:\n      - web\n      - redis"
            )
            services.append(worker)

        volumes_block = ""
        if self.config.uses_postgres:
            volumes_block = "\nvolumes:\n  postgres_data:"

        services_block = "\n\n".join(services)
        compose = f"""version: '3.8'

services:
{services_block}
{volumes_block}
"""
        create_file(
            self.project_root / "docker-compose.yml", compose,
            tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose,
        )

        # .dockerignore
        dockerignore = """__pycache__
*.pyc
.env
.git
.gitignore
venv/
.venv/
*.md
.idea/
.vscode/
"""
        create_file(
            self.project_root / ".dockerignore", dockerignore,
            tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose,
        )

    def _generate_github_actions(self):
        """Generate GitHub Actions CI workflow."""
        test_db_service = ""
        if self.config.uses_postgres:
            test_db_service = """
    services:
      postgres:
        image: postgres:16-alpine
        env:
          POSTGRES_DB: test_db
          POSTGRES_USER: postgres
          POSTGRES_PASSWORD: postgres
        ports:
          - 5432:5432
        options: >-
          --health-cmd pg_isready
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5"""

        content = f"""name: CI

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]

jobs:
  test:
    runs-on: ubuntu-latest{test_db_service}

    steps:
      - uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.12'

      - name: Install dependencies
        run: |
          python -m pip install --upgrade pip
          pip install -r {self._ci_requirements_file()}

      - name: Run tests
        run: python manage.py test
        env:
          DJANGO_ENV: {self._ci_django_env()}
          SECRET_KEY: test-secret-key-for-ci
"""
        create_file(
            self.project_root / ".github" / "workflows" / "ci.yml", content,
            tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose,
        )

    def _ci_requirements_file(self) -> str:
        return "requirements/development.txt" if self.config.is_modular_monolith else "requirements.txt"

    def _ci_django_env(self) -> str:
        return "test" if self.config.is_modular_monolith else "local"

    # ── Helpers ──────────────────────────────────────────────────

    @staticmethod
    def _get_version() -> str:
        from api_forge import __version__
        return __version__

    # ── App File Helpers (used by subclass generators) ───────────

    def _write_app_models(self, app_dir: Path, app_name: str):
        """Generate models.py with commented starter code."""
        content = f'''"""
Models for the {app_name} app.

When you create or modify models, run:
    python manage.py makemigrations
    python manage.py migrate
"""
from django.db import models


# ── Base Model (optional) ────────────────────────────────────────
# Uncomment this to use a shared base model across your app.

# class BaseModel(models.Model):
#     """Abstract base model with timestamps."""
#     created_at = models.DateTimeField(auto_now_add=True)
#     updated_at = models.DateTimeField(auto_now=True)
#
#     class Meta:
#         abstract = True


# ── Example Model ────────────────────────────────────────────────
# Uncomment and adapt this after defining your business fields.

# class Example(models.Model):
#     """Example model — replace with your actual model."""
#     name = models.CharField(max_length=255)
#     description = models.TextField(blank=True, default="")
#     is_active = models.BooleanField(default=True)
#     created_at = models.DateTimeField(auto_now_add=True)
#     updated_at = models.DateTimeField(auto_now=True)
#
#     class Meta:
#         ordering = ["-created_at"]
#         verbose_name_plural = "examples"
#
#     def __str__(self):
#         return self.name
'''
        create_file(app_dir / "models.py", content, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)

    def _write_app_views(self, app_dir: Path, app_name: str):
        """Generate views.py with DRF starter code."""
        content = f'''"""
API views for the {app_name} app.
"""
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

# from apps.{app_name}.serializers import ExampleSerializer
# from apps.{app_name}.services import ExampleService


class HealthCheckView(APIView):
    """Simple health check endpoint."""

    permission_classes = []  # Public endpoint

    def get(self, request):
        return Response(
            {{"status": "healthy", "app": "{app_name}"}},
            status=status.HTTP_200_OK,
        )


# ── Example Views ────────────────────────────────────────────────
# Uncomment and adapt these after creating your models and serializers.

# class ExampleListCreateView(APIView):
#     """List and create examples."""
#
#     def get(self, request):
#         # examples = ExampleService.get_all()
#         # serializer = ExampleSerializer(examples, many=True)
#         # return Response(serializer.data)
#         return Response([])
#
#     def post(self, request):
#         # serializer = ExampleSerializer(data=request.data)
#         # serializer.is_valid(raise_exception=True)
#         # instance = ExampleService.create(**serializer.validated_data)
#         # return Response(ExampleSerializer(instance).data, status=status.HTTP_201_CREATED)
#         return Response(status=status.HTTP_201_CREATED)
'''
        create_file(app_dir / "views.py", content, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)

    def _write_app_serializers(self, app_dir: Path, app_name: str):
        """Generate serializers.py."""
        content = f'''"""
Serializers for the {app_name} app.
"""
from rest_framework import serializers

# from apps.{app_name}.models import Example


# ── Example Serializer ───────────────────────────────────────────
# Uncomment after creating your models.

# class ExampleSerializer(serializers.ModelSerializer):
#     class Meta:
#         model = Example
#         fields = ["id", "name", "description", "is_active", "created_at", "updated_at"]
#         read_only_fields = ["id", "created_at", "updated_at"]
'''
        create_file(app_dir / "serializers.py", content, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)

    def _write_app_urls(self, app_dir: Path, app_name: str):
        """Generate urls.py."""
        content = f'''"""
URL patterns for the {app_name} app.
"""
from django.urls import path

from apps.{app_name}.views import HealthCheckView

app_name = "{app_name}"

urlpatterns = [
    path("health/", HealthCheckView.as_view(), name="health-check"),

    # Add your URL patterns here:
    # path("examples/", ExampleListCreateView.as_view(), name="example-list-create"),
    # path("examples/<int:pk>/", ExampleDetailView.as_view(), name="example-detail"),
]
'''
        create_file(app_dir / "urls.py", content, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)

    def _write_app_admin(self, app_dir: Path, app_name: str):
        """Generate admin.py."""
        content = f'''"""
Admin configuration for the {app_name} app.
"""
from django.contrib import admin

# from apps.{app_name}.models import Example


# ── Example Admin ────────────────────────────────────────────────
# Uncomment after creating your models.

# @admin.register(Example)
# class ExampleAdmin(admin.ModelAdmin):
#     list_display = ["name", "is_active", "created_at"]
#     list_filter = ["is_active", "created_at"]
#     search_fields = ["name", "description"]
#     ordering = ["-created_at"]
'''
        create_file(app_dir / "admin.py", content, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)

    def _write_app_services(self, app_dir: Path, app_name: str):
        """Generate services.py — business logic layer."""
        content = f'''"""
Business logic / service layer for the {app_name} app.

Keep your views thin — put business logic here.
"""

# from apps.{app_name}.models import Example


# class ExampleService:
#     """Service class for Example operations."""
#
#     @staticmethod
#     def get_all(*, is_active: bool = True):
#         """Get all active examples."""
#         return Example.objects.filter(is_active=is_active)
#
#     @staticmethod
#     def get_by_id(pk: int):
#         """Get a single example by ID."""
#         return Example.objects.get(pk=pk)
#
#     @staticmethod
#     def create(**kwargs):
#         """Create a new example."""
#         return Example.objects.create(**kwargs)
#
#     @staticmethod
#     def update(pk: int, **kwargs):
#         """Update an existing example."""
#         Example.objects.filter(pk=pk).update(**kwargs)
#         return Example.objects.get(pk=pk)
#
#     @staticmethod
#     def delete(pk: int):
#         """Delete an example."""
#         Example.objects.filter(pk=pk).delete()
'''
        create_file(app_dir / "services.py", content, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)

    def _write_app_selectors(self, app_dir: Path, app_name: str):
        """Generate selectors.py — query/selector layer."""
        content = f'''"""
Selectors (query layer) for the {app_name} app.

Use selectors for complex queries and data retrieval logic.
Keep services focused on write operations and business rules.
"""

# from apps.{app_name}.models import Example


# class ExampleSelector:
#     """Selector class for Example queries."""
#
#     @staticmethod
#     def list(*, is_active: bool | None = None):
#         """List examples with optional filtering."""
#         qs = Example.objects.all()
#         if is_active is not None:
#             qs = qs.filter(is_active=is_active)
#         return qs
#
#     @staticmethod
#     def get_by_id(pk: int):
#         """Get a single example by primary key."""
#         return Example.objects.filter(pk=pk).first()
#
#     @staticmethod
#     def search(query: str):
#         """Search examples by name or description."""
#         return Example.objects.filter(
#             models.Q(name__icontains=query) | models.Q(description__icontains=query)
#         )
'''
        create_file(app_dir / "selectors.py", content, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)

    def _write_app_tests(self, app_dir: Path, app_name: str):
        """Generate tests.py."""
        content = f'''"""
Tests for the {app_name} app.
"""
from django.test import TestCase
from rest_framework.test import APITestCase, APIClient
from rest_framework import status


class {to_pascal_case(app_name)}HealthCheckTest(APITestCase):
    """Test the health check endpoint."""

    def setUp(self):
        self.client = APIClient()

    def test_health_check_returns_200(self):
        """Health check endpoint should return 200 OK."""
        response = self.client.get("/api/v1/{app_name}/health/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["status"], "healthy")


# ── Example Tests ────────────────────────────────────────────────
# Uncomment after creating your models and views.

# class ExampleTests(APITestCase):
#     def setUp(self):
#         self.client = APIClient()
#
#     def test_list_examples(self):
#         response = self.client.get("/api/v1/{app_name}/examples/")
#         self.assertEqual(response.status_code, status.HTTP_200_OK)
'''
        create_file(app_dir / "tests.py", content, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)

    def _write_app_permissions(self, app_dir: Path, app_name: str):
        """Generate permissions.py."""
        content = f'''"""
Custom permissions for the {app_name} app.
"""
from rest_framework.permissions import BasePermission


# class IsOwner(BasePermission):
#     """Allow access only to the owner of an object."""
#
#     def has_object_permission(self, request, view, obj):
#         return obj.owner == request.user


# class IsAdminOrReadOnly(BasePermission):
#     """Allow full access to admins, read-only for others."""
#
#     def has_permission(self, request, view):
#         if request.method in ("GET", "HEAD", "OPTIONS"):
#             return True
#         return request.user and request.user.is_staff
'''
        create_file(app_dir / "permissions.py", content, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)

    def _write_app_constants(self, app_dir: Path, app_name: str):
        """Generate constants.py and choices.py."""
        constants = f'''"""
Constants for the {app_name} app.
"""

# Example:
# MAX_NAME_LENGTH = 255
# DEFAULT_PAGE_SIZE = 20
'''
        choices = f'''"""
Choice fields for the {app_name} app.

Use Django's TextChoices / IntegerChoices for model field choices.
"""
from django.db import models


# class StatusChoices(models.TextChoices):
#     ACTIVE = "active", "Active"
#     INACTIVE = "inactive", "Inactive"
#     ARCHIVED = "archived", "Archived"
'''
        create_file(app_dir / "constants.py", constants, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)
        create_file(app_dir / "choices.py", choices, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)

    def _write_app_apps_config(self, app_dir: Path, app_name: str):
        """Generate apps.py with proper AppConfig."""
        class_name = to_pascal_case(app_name)
        content = f'''"""
App configuration for {app_name}.
"""
from django.apps import AppConfig


class {class_name}Config(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.{app_name}"
    label = "{app_name}"
    verbose_name = "{to_pascal_case(app_name)}"
'''
        create_file(app_dir / "apps.py", content, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)

    def _write_app_tasks(self, app_dir: Path, app_name: str):
        """Generate tasks.py for Celery (only if Celery is enabled)."""
        if not self.config.celery:
            return

        content = f'''"""
Celery tasks for the {app_name} app.
"""
from celery import shared_task


# @shared_task
# def example_task(param: str) -> str:
#     """
#     An example background task.
#
#     Usage:
#         from apps.{app_name}.tasks import example_task
#         example_task.delay("hello")
#     """
#     # Your task logic here
#     return f"Processed: {{param}}"
'''
        create_file(app_dir / "tasks.py", content, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)

    def _create_simple_app(self, app_dir: Path, app_name: str):
        """
        Create a complete app with flat file structure.
        Used by simple generators and as the base for all app types.
        """
        create_directory(app_dir, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)
        ensure_init_file(app_dir, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)

        self._write_app_apps_config(app_dir, app_name)
        self._write_app_models(app_dir, app_name)
        self._write_app_views(app_dir, app_name)
        self._write_app_serializers(app_dir, app_name)
        self._write_app_urls(app_dir, app_name)
        self._write_app_admin(app_dir, app_name)
        self._write_app_services(app_dir, app_name)
        self._write_app_selectors(app_dir, app_name)
        self._write_app_permissions(app_dir, app_name)
        self._write_app_tests(app_dir, app_name)
        self._write_app_constants(app_dir, app_name)
        self._write_app_tasks(app_dir, app_name)
