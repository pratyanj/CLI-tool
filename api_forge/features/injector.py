"""
Post-generation feature injector.

Detects an existing API Forger project and adds features
(Docker, Celery, Swagger, GitHub Actions, deployment configs,
model templates) without regenerating the entire project.
"""

from __future__ import annotations

import re
from pathlib import Path

from api_forge.config import ProjectConfig
from api_forge.utils.console import print_error, print_info, print_success, print_warning
from api_forge.utils.file_ops import FileTracker, create_file


# ── Project Detection ────────────────────────────────────────────


class ProjectDetector:
    """
    Detect and inspect an existing API Forger / Django project.

    Looks for key markers:
      - manage.py
      - config/settings/ (or settings.py)
      - apps/ directory
      - requirements.txt
    """

    def __init__(self, project_dir: Path):
        self.project_dir = project_dir
        self._info: dict | None = None

    @property
    def info(self) -> dict:
        if self._info is None:
            self._info = self._detect()
        return self._info

    @property
    def is_valid_project(self) -> bool:
        return self.info["is_valid"]

    def _detect(self) -> dict:
        """Scan the project directory for key files and structure."""
        d = self.project_dir

        has_split_reqs = (d / "requirements" / "base.txt").is_file()
        info = {
            "is_valid": False,
            "has_manage_py": (d / "manage.py").exists(),
            "has_requirements": (d / "requirements.txt").exists() or has_split_reqs,
            "has_split_requirements": has_split_reqs,
            "has_config_dir": (d / "config").is_dir(),
            "has_apps_dir": (d / "apps").is_dir(),
            "has_settings_split": (d / "config" / "settings").is_dir(),
            "has_docker": (d / "Dockerfile").exists() or (d / "docker-compose.yml").exists(),
            "has_celery": False,
            "has_swagger": False,
            "has_redis": False,
            "has_github_actions": (d / ".github" / "workflows").is_dir(),
            "has_makefile": (d / "Makefile").exists(),
            "existing_apps": [],
            "deploy_platform": "none",
        }

        # Check requirements.txt or requirements/*.txt for installed packages
        if info["has_requirements"]:
            req_parts = []
            if (d / "requirements.txt").is_file():
                req_parts.append((d / "requirements.txt").read_text(encoding="utf-8"))
            if has_split_reqs:
                for p in (d / "requirements").glob("*.txt"):
                    req_parts.append(p.read_text(encoding="utf-8"))
            req_content = "\n".join(req_parts).lower()
            info["has_celery"] = "celery" in req_content
            info["has_swagger"] = "drf-spectacular" in req_content
            info["has_redis"] = "redis" in req_content

        # Detect existing apps
        if info["has_apps_dir"]:
            info["existing_apps"] = [
                p.name for p in (d / "apps").iterdir()
                if p.is_dir() and (p / "__init__.py").exists()
            ]

        # Detect deployment platform
        if (d / "Procfile").exists():
            info["deploy_platform"] = "heroku"
        elif (d / "railway.toml").exists():
            info["deploy_platform"] = "railway"
        elif (d / "render.yaml").exists():
            info["deploy_platform"] = "render"

        # Valid if it has manage.py and either config dir or settings
        info["is_valid"] = info["has_manage_py"] and (
            info["has_config_dir"] or (d / "settings.py").exists()
        )

        return info


# ── Feature Injectors ────────────────────────────────────────────


class FeatureInjector:
    """
    Inject features into an existing project.

    Each `add_*` method handles one feature:
      - Checks if already present
      - Creates new files
      - Modifies requirements.txt
      - Modifies settings if needed
    """

    def __init__(self, project_dir: Path):
        self.project_dir = project_dir
        self.detector = ProjectDetector(project_dir)
        self.tracker = FileTracker()
        self._changes: list[str] = []

    @property
    def changes(self) -> list[str]:
        return self._changes

    def _log_change(self, msg: str):
        self._changes.append(msg)
        print_success(msg)

    def _log_skip(self, msg: str):
        print_info(msg)

    # ── Requirements helpers ─────────────────────────────────────

    def _resolve_requirements_file(self) -> Path | None:
        """Locate requirements.txt or requirements/base.txt."""
        req_file = self.project_dir / "requirements.txt"
        if req_file.exists():
            return req_file
        split_base = self.project_dir / "requirements" / "base.txt"
        return split_base if split_base.exists() else None

    def _add_to_requirements(self, packages: list[str]):
        """Append packages to requirements.txt (or requirements/base.txt) if not already present."""
        req_file = self._resolve_requirements_file()
        if req_file is None:
            return

        existing = req_file.read_text(encoding="utf-8")
        additions = []

        for pkg in packages:
            pkg_name = pkg.split(">=")[0].split("==")[0].split("<")[0]
            if pkg_name not in existing:
                additions.append(pkg)

        if additions:
            with open(req_file, "a", encoding="utf-8") as f:
                f.write("\n# Added by api-forger add-feature\n")
                f.write("\n".join(additions) + "\n")
            self.tracker.add_file(str(req_file))
            self._log_change(f"Added to {req_file.name}: {', '.join(additions)}")

    def _add_to_installed_apps(self, app_labels: list[str]):
        """Add app labels to INSTALLED_APPS in base settings."""
        settings_file = self.project_dir / "config" / "settings" / "base.py"
        if not settings_file.exists():
            settings_file = self.project_dir / "config" / "settings.py"
        if not settings_file.exists():
            print_warning("Could not locate settings file to modify INSTALLED_APPS.")
            return

        content = settings_file.read_text(encoding="utf-8")

        for label in app_labels:
            if f'"{label}"' in content or f"'{label}'" in content:
                continue

            # Insert before the closing bracket of THIRD_PARTY_APPS or INSTALLED_APPS
            # Try THIRD_PARTY_APPS first
            for var_name in ["THIRD_PARTY_APPS", "INSTALLED_APPS"]:
                pattern = rf'({var_name}\s*=\s*\[.*?)(])'
                match = re.search(pattern, content, re.DOTALL)
                if match:
                    insert_point = match.end(1)
                    content = content[:insert_point] + f'    "{label}",\n' + content[insert_point:]
                    self._log_change(f"Added '{label}' to {var_name}")
                    break

        settings_file.write_text(content, encoding="utf-8")

    # ── Docker ───────────────────────────────────────────────────

    def add_docker(self) -> bool:
        """Add Docker support to the project."""
        if self.detector.info["has_docker"]:
            self._log_skip("Docker is already configured — skipping.")
            return False

        project_name = self.project_dir.name

        if self.detector.info.get("has_split_requirements"):
            req_copy = "COPY requirements/ ./requirements/"
            req_install = "requirements/production.txt"
        else:
            req_copy = "COPY requirements.txt ."
            req_install = "requirements.txt"

        # Dockerfile
        dockerfile = f"""# Multi-stage build
FROM python:3.12-slim as builder

WORKDIR /app
{req_copy}
RUN pip install --no-cache-dir -r {req_install}

FROM python:3.12-slim
WORKDIR /app

COPY --from=builder /usr/local/lib/python3.12/site-packages /usr/local/lib/python3.12/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin
COPY . .

EXPOSE 8000
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "3"]
"""
        create_file(self.project_dir / "Dockerfile", dockerfile, tracker=self.tracker)

        # docker-compose.yml
        compose = f"""version: "3.9"

services:
  web:
    build: .
    ports:
      - "8000:8000"
    env_file:
      - .env
    volumes:
      - .:/app
    command: python manage.py runserver 0.0.0.0:8000
"""
        create_file(self.project_dir / "docker-compose.yml", compose, tracker=self.tracker)

        # .dockerignore
        dockerignore = """__pycache__
*.pyc
.git
.env
*.egg-info
venv/
.venv/
node_modules/
"""
        create_file(self.project_dir / ".dockerignore", dockerignore, tracker=self.tracker)

        self._add_to_requirements(["gunicorn>=22.0.0"])
        self._log_change("Added Dockerfile + docker-compose.yml + .dockerignore")
        return True

    # ── Celery ───────────────────────────────────────────────────

    def add_celery(self) -> bool:
        """Add Celery support to the project."""
        if self.detector.info["has_celery"]:
            self._log_skip("Celery is already configured — skipping.")
            return False

        # celery.py in config/
        celery_module = '''"""
Celery application configuration.
"""
import os
from celery import Celery

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

app = Celery("config")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()


@app.task(bind=True, ignore_result=True)
def debug_task(self):
    """Print request info — useful for testing."""
    print(f"Request: {self.request!r}")
'''
        create_file(self.project_dir / "config" / "celery.py", celery_module, tracker=self.tracker)

        # Update config/__init__.py
        init_file = self.project_dir / "config" / "__init__.py"
        if init_file.exists():
            existing = init_file.read_text(encoding="utf-8")
            if "celery_app" not in existing:
                addition = '\nfrom config.celery import app as celery_app\n\n__all__ = ("celery_app",)\n'
                init_file.write_text(existing + addition, encoding="utf-8")

        self._add_to_requirements(["celery>=5.4.0", "redis>=5.0.0"])
        self._add_to_installed_apps(["django_celery_beat"])
        self._log_change("Added Celery config (config/celery.py)")
        return True

    # ── Swagger ──────────────────────────────────────────────────

    def add_swagger(self) -> bool:
        """Add Swagger/OpenAPI (drf-spectacular) support."""
        if self.detector.info["has_swagger"]:
            self._log_skip("Swagger is already configured — skipping.")
            return False

        self._add_to_requirements(["drf-spectacular>=0.27.0"])
        self._add_to_installed_apps(["drf_spectacular"])

        # Add URL patterns hint
        urls_file = self.project_dir / "config" / "urls.py"
        if urls_file.exists():
            content = urls_file.read_text(encoding="utf-8")
            if "SpectacularAPIView" not in content:
                swagger_urls = '''
# Swagger / OpenAPI — added by api-forger add-feature
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

urlpatterns += [
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
]
'''
                urls_file.write_text(content + swagger_urls, encoding="utf-8")

        self._log_change("Added drf-spectacular + Swagger UI at /api/docs/")
        return True

    # ── GitHub Actions ───────────────────────────────────────────

    def add_github_actions(self) -> bool:
        """Add GitHub Actions CI workflow."""
        if self.detector.info["has_github_actions"]:
            self._log_skip("GitHub Actions is already configured — skipping.")
            return False

        project_name = self.project_dir.name
        req_install = (
            "requirements/development.txt"
            if self.detector.info.get("has_split_requirements")
            else "requirements.txt"
        )
        django_env = (
            "test"
            if (self.project_dir / "config" / "settings" / "test.py").exists()
            else "local"
        )
        workflow = f"""name: CI

on:
  push:
    branches: [ main, develop ]
  pull_request:
    branches: [ main ]

jobs:
  test:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        python-version: ["3.11", "3.12"]

    steps:
      - uses: actions/checkout@v4

      - name: Set up Python ${{{{ matrix.python-version }}}}
        uses: actions/setup-python@v5
        with:
          python-version: ${{{{ matrix.python-version }}}}

      - name: Install dependencies
        run: |
          python -m pip install --upgrade pip
          pip install -r {req_install}

      - name: Run tests
        run: python manage.py test --verbosity=2
        env:
          DJANGO_ENV: {django_env}
          SECRET_KEY: test-secret-key-for-ci
"""
        create_file(
            self.project_dir / ".github" / "workflows" / "ci.yml",
            workflow, tracker=self.tracker,
        )
        self._log_change("Added GitHub Actions CI workflow (.github/workflows/ci.yml)")
        return True

    # ── Redis ────────────────────────────────────────────────────

    def add_redis(self) -> bool:
        """Add Redis caching support."""
        if self.detector.info["has_redis"]:
            self._log_skip("Redis is already configured — skipping.")
            return False

        self._add_to_requirements(["django-redis>=5.4.0", "redis>=5.0.0"])
        self._add_to_installed_apps(["django_redis"])
        self._log_change("Added Redis caching packages")
        return True

    # ── Deployment ───────────────────────────────────────────────

    def add_deployment(self, platform: str) -> bool:
        """Add deployment configs for a platform."""
        if self.detector.info["deploy_platform"] != "none":
            self._log_skip(
                f"Deployment already configured ({self.detector.info['deploy_platform']}) — skipping."
            )
            return False

        from api_forge.features.deployment import DeploymentGenerator

        from api_forge.config import ArchitectureType
        arch = (
            ArchitectureType.MODULAR_MONOLITH
            if self.detector.info.get("has_split_requirements")
            else ArchitectureType.DRF
        )
        # Build a minimal config to drive the generator
        config = ProjectConfig(
            name=self.project_dir.name,
            type=arch,
            deploy=platform,
            docker=self.detector.info["has_docker"],
            celery=self.detector.info["has_celery"],
            redis=self.detector.info["has_redis"],
            output_dir=self.project_dir.parent,
        )
        gen = DeploymentGenerator(config, self.tracker, self.project_dir)
        gen.generate()
        self._log_change(f"Added {platform.capitalize()} deployment configs")
        return True

    # ── Makefile ─────────────────────────────────────────────────

    def add_makefile(self) -> bool:
        """Add a Makefile if not present."""
        if self.detector.info["has_makefile"]:
            self._log_skip("Makefile already exists — skipping.")
            return False

        from api_forge.features.makefile import MakefileGenerator

        from api_forge.config import ArchitectureType
        arch = (
            ArchitectureType.MODULAR_MONOLITH
            if self.detector.info.get("has_split_requirements")
            else ArchitectureType.DRF
        )
        config = ProjectConfig(
            name=self.project_dir.name,
            type=arch,
            docker=self.detector.info["has_docker"],
            celery=self.detector.info["has_celery"],
            swagger=self.detector.info["has_swagger"],
            output_dir=self.project_dir.parent,
        )
        gen = MakefileGenerator(config, self.tracker, self.project_dir)
        gen.generate()
        self._log_change("Added Makefile with dev commands")
        return True

    # ── Model Templates ──────────────────────────────────────────

    def add_model_templates(self, template_names: list[str]) -> bool:
        """Add pre-built model templates."""
        from api_forge.features.model_templates import ModelTemplateGenerator, AVAILABLE_TEMPLATES

        existing_apps = set(self.detector.info["existing_apps"])
        to_add = []

        for name in template_names:
            if name not in AVAILABLE_TEMPLATES:
                print_warning(f"Unknown model template: '{name}' — skipping.")
                continue
            app_name = AVAILABLE_TEMPLATES[name]["app_name"]
            if app_name in existing_apps:
                self._log_skip(f"App '{app_name}' already exists — skipping template '{name}'.")
                continue
            to_add.append(name)

        if not to_add:
            return False

        config = ProjectConfig(
            name=self.project_dir.name,
            output_dir=self.project_dir.parent,
        )
        gen = ModelTemplateGenerator(config, self.tracker, self.project_dir)
        gen.generate(to_add)
        self._log_change(f"Added model templates: {', '.join(to_add)}")
        return True


# ── Feature Registry ─────────────────────────────────────────────

INJECTABLE_FEATURES = {
    "docker": {
        "description": "Dockerfile + docker-compose.yml",
        "method": "add_docker",
    },
    "celery": {
        "description": "Celery background tasks with Redis broker",
        "method": "add_celery",
    },
    "swagger": {
        "description": "Swagger/OpenAPI documentation (drf-spectacular)",
        "method": "add_swagger",
    },
    "github-actions": {
        "description": "GitHub Actions CI/CD workflow",
        "method": "add_github_actions",
    },
    "redis": {
        "description": "Redis caching (django-redis)",
        "method": "add_redis",
    },
    "makefile": {
        "description": "Dev automation Makefile",
        "method": "add_makefile",
    },
}

DEPLOY_FEATURES = {
    "deploy-heroku": "heroku",
    "deploy-railway": "railway",
    "deploy-render": "render",
}
