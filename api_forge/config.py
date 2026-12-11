"""
Project configuration model.

Defines the ProjectConfig dataclass that holds all user choices
and sensible defaults for project generation.
"""

from __future__ import annotations

import secrets
import string
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path


class ArchitectureType(str, Enum):
    """Supported architecture types."""

    DRF = "drf"
    MODULAR_MONOLITH = "modular-monolith"
    MICROSERVICES = "microservices"


class TemplateStyle(str, Enum):
    """Supported DRF template styles."""

    SIMPLE = "simple"
    LAYERED = "layered"
    FEATURE_BASED = "feature-based"


class AuthType(str, Enum):
    """Supported authentication types."""

    NONE = "none"
    SESSION = "session"
    JWT = "jwt"


class DatabaseType(str, Enum):
    """Supported database types."""

    SQLITE = "sqlite"
    POSTGRES = "postgres"


def _generate_secret_key(length: int = 50) -> str:
    """Generate a cryptographically secure Django SECRET_KEY."""
    charset = string.ascii_letters + string.digits + string.punctuation
    # Exclude characters that can break .env files: quotes, backslash, dollar, backtick, hash
    safe_chars = "".join(c for c in charset if c not in r"""'"\\$`#""")
    return "".join(secrets.choice(safe_chars) for _ in range(length))


@dataclass
class ProjectConfig:
    """
    Holds all configuration for a project generation run.

    Every CLI option maps to a field here. The generator reads this
    config to decide what files and code to produce.
    """

    # ── Required ──────────────────────────────────────────────
    name: str  # Project name (validated Python identifier)

    # ── Architecture ──────────────────────────────────────────
    type: ArchitectureType = ArchitectureType.DRF
    template: TemplateStyle = TemplateStyle.LAYERED

    # ── Authentication ────────────────────────────────────────
    auth: AuthType = AuthType.NONE

    # ── Database ──────────────────────────────────────────────
    database: DatabaseType = DatabaseType.SQLITE

    # ── Optional Features (boolean flags) ─────────────────────
    docker: bool = False
    swagger: bool = True
    celery: bool = False
    redis: bool = False
    github_actions: bool = False

    # ── Microservices-specific ────────────────────────────────
    services: list[str] = field(default_factory=list)
    monorepo: bool = False

    # ── Custom Apps (Phase 4) ─────────────────────────────────
    apps: list[str] = field(default_factory=list)

    # ── Model Templates (Phase 4) ─────────────────────────────
    models: list[str] = field(default_factory=list)

    # ── Deployment (Phase 4) ──────────────────────────────────
    deploy: str = "none"  # none, heroku, railway, render

    # ── Output ────────────────────────────────────────────────
    output_dir: Path = field(default_factory=lambda: Path.cwd())
    overwrite: bool = False
    dry_run: bool = False
    verbose: bool = False

    # ── Generated (not user-facing) ───────────────────────────
    secret_key: str = field(default_factory=_generate_secret_key)

    # ── Derived Properties ────────────────────────────────────

    @property
    def project_dir(self) -> Path:
        """Full path to the generated project root."""
        return self.output_dir / self.name

    @property
    def is_microservices(self) -> bool:
        return self.type == ArchitectureType.MICROSERVICES

    @property
    def is_drf(self) -> bool:
        return self.type == ArchitectureType.DRF

    @property
    def is_modular_monolith(self) -> bool:
        return self.type == ArchitectureType.MODULAR_MONOLITH

    @property
    def uses_postgres(self) -> bool:
        return self.database == DatabaseType.POSTGRES

    @property
    def uses_jwt(self) -> bool:
        return self.auth == AuthType.JWT

    @property
    def uses_session_auth(self) -> bool:
        return self.auth == AuthType.SESSION

    @property
    def default_apps(self) -> list[str]:
        """
        Return the list of apps to scaffold.
        Uses custom --apps if provided, otherwise defaults.
        """
        if self.is_microservices:
            return self.services
        if self.apps:
            return self.apps
        return ["core"]

    def get_requirements(self) -> list[str]:
        """
        Build the list of pip packages needed for the generated project.
        """
        packages = [
            "django>=5.0,<6.0",
            "djangorestframework>=3.15.0",
            "python-decouple>=3.8",
        ]

        if self.uses_jwt:
            packages.append("djangorestframework-simplejwt>=5.3.0")

        if self.uses_postgres:
            packages.append("psycopg2-binary>=2.9.9")

        if self.swagger:
            packages.append("drf-spectacular>=0.27.0")

        if self.celery:
            packages.append("celery>=5.4.0")

        if self.redis:
            packages.append("django-redis>=5.4.0")
            packages.append("redis>=5.0.0")

        if self.docker:
            packages.append("gunicorn>=22.0.0")

        if self.celery and not self.redis:
            # Celery needs a broker — default to Redis
            packages.append("redis>=5.0.0")

        # Always useful
        packages.append("django-cors-headers>=4.3.0")

        # Deployment dependencies
        if self.deploy in ("heroku", "railway", "render"):
            packages.append("gunicorn>=22.0.0")
            packages.append("whitenoise>=6.5.0")
        if self.deploy == "heroku":
            packages.append("dj-database-url>=2.1.0")
        if self.deploy == "render":
            packages.append("dj-database-url>=2.1.0")

        return sorted(set(packages))

    def get_split_requirements(self) -> dict[str, list[str]]:
        """
        Return environment-split requirement lists for modular monolith projects:
        base, development, and production.
        """
        base = [
            pkg
            for pkg in self.get_requirements()
            if not pkg.startswith(("gunicorn", "whitenoise"))
        ]
        development = [
            "-r base.txt",
            "pytest>=8.0.0",
            "pytest-django>=4.8.0",
            "ruff>=0.4.0",
        ]
        production = [
            "-r base.txt",
            "gunicorn>=22.0.0",
            "whitenoise>=6.5.0",
        ]
        return {
            "base": base,
            "development": development,
            "production": production,
        }

    def summary_dict(self) -> dict:
        """Return a dictionary summary for display purposes."""
        data = {
            "Project Name": self.name,
            "Architecture": self.type.value,
            "Output Dir": str(self.project_dir),
        }

        if self.is_drf:
            data["Template"] = self.template.value

        data["Auth"] = self.auth.value
        data["Database"] = self.database.value
        data["Docker"] = "✓" if self.docker else "✗"
        data["Swagger"] = "✓" if self.swagger else "✗"
        data["Celery"] = "✓" if self.celery else "✗"
        data["Redis"] = "✓" if self.redis else "✗"
        data["GitHub Actions"] = "✓" if self.github_actions else "✗"

        if self.is_microservices:
            data["Services"] = ", ".join(self.services) if self.services else "—"
            data["Monorepo"] = "✓" if self.monorepo else "✗"

        if self.apps:
            data["Custom Apps"] = ", ".join(self.apps)

        if self.models:
            data["Model Templates"] = ", ".join(self.models)

        if self.deploy != "none":
            data["Deploy Target"] = self.deploy.capitalize()

        return data
