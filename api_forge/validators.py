"""
Input validation for project generation.

Validates user inputs and catches edge cases before any files
are created. Returns clear, actionable error messages.
"""

from __future__ import annotations

import keyword
import re
from pathlib import Path

from api_forge.config import ArchitectureType, ProjectConfig


# ── Reserved Names ───────────────────────────────────────────────

# Python keywords and builtins that cannot be used as project/app names
PYTHON_RESERVED: set[str] = set(keyword.kwlist) | set(dir(__builtins__)) if isinstance(__builtins__, dict) else set(keyword.kwlist) | set(dir(__builtins__))

# Django built-in app labels — using these would cause conflicts
DJANGO_RESERVED_APPS: set[str] = {
    "admin", "auth", "contenttypes", "sessions", "messages",
    "staticfiles", "sites", "flatpages", "redirects", "sitemaps",
    "syndication", "postgres", "gis", "humanize",
}

# Names that shadow common Django/Python modules
MODULE_SHADOW_NAMES: set[str] = {
    "django", "rest_framework", "celery", "redis", "test",
    "config", "settings", "manage", "setup", "pip", "site",
    "os", "sys", "json", "logging", "email", "http", "collections",
}

# Windows reserved filenames
WINDOWS_RESERVED: set[str] = {
    "con", "prn", "aux", "nul",
    *(f"com{i}" for i in range(1, 10)),
    *(f"lpt{i}" for i in range(1, 10)),
}

# Maximum path length for Windows
WINDOWS_MAX_PATH = 260


class ValidationError(Exception):
    """Raised when input validation fails."""

    def __init__(self, message: str, hint: str | None = None):
        self.message = message
        self.hint = hint
        super().__init__(message)


class ValidationResult:
    """Collects multiple validation warnings and errors."""

    def __init__(self):
        self.errors: list[str] = []
        self.warnings: list[str] = []

    def add_error(self, message: str):
        self.errors.append(message)

    def add_warning(self, message: str):
        self.warnings.append(message)

    @property
    def is_valid(self) -> bool:
        return len(self.errors) == 0

    def raise_if_invalid(self):
        """Raise a ValidationError if there are any errors."""
        if not self.is_valid:
            combined = "\n".join(f"  • {e}" for e in self.errors)
            raise ValidationError(f"Validation failed:\n{combined}")


# ── Name Validation ──────────────────────────────────────────────

def validate_project_name(name: str) -> ValidationResult:
    """
    Validate the project name is safe for use as a Python package
    and filesystem directory.
    """
    result = ValidationResult()

    if not name:
        result.add_error("Project name cannot be empty.")
        return result

    # Must be a valid Python identifier (letters, digits, underscores; not starting with digit)
    if not name.isidentifier():
        result.add_error(
            f"'{name}' is not a valid Python identifier. "
            "Use only letters, digits, and underscores. Cannot start with a digit."
        )

    # Check Python reserved words
    if name.lower() in PYTHON_RESERVED:
        result.add_error(
            f"'{name}' is a Python reserved keyword and cannot be used as a project name."
        )

    # Check Django reserved app names
    if name.lower() in DJANGO_RESERVED_APPS:
        result.add_error(
            f"'{name}' conflicts with a built-in Django app. "
            "Choose a different name to avoid import conflicts."
        )

    # Check module shadow names
    if name.lower() in MODULE_SHADOW_NAMES:
        result.add_warning(
            f"'{name}' shadows a common Python/Django module. "
            "This may cause import issues. Consider a more specific name."
        )

    # Check Windows reserved names
    if name.lower() in WINDOWS_RESERVED:
        result.add_error(
            f"'{name}' is a reserved filename on Windows and cannot be used."
        )

    # Length check
    if len(name) > 50:
        result.add_warning(
            f"Project name is {len(name)} characters long. "
            "Consider a shorter name for better usability."
        )

    # Check for consecutive underscores
    if "__" in name:
        result.add_warning(
            "Project name contains consecutive underscores. "
            "This is valid but unconventional."
        )

    return result


def validate_service_name(name: str, index: int = 0) -> ValidationResult:
    """Validate a single service name for microservices architecture."""
    result = ValidationResult()

    if not name:
        result.add_error(f"Service name at position {index + 1} cannot be empty.")
        return result

    if not name.isidentifier():
        result.add_error(
            f"Service name '{name}' is not a valid Python identifier. "
            "Use only letters, digits, and underscores."
        )

    if name.lower() in PYTHON_RESERVED:
        result.add_error(f"Service name '{name}' is a Python reserved keyword.")

    if name.lower() in DJANGO_RESERVED_APPS:
        result.add_error(
            f"Service name '{name}' conflicts with a Django built-in app."
        )

    return result


# ── Directory Validation ─────────────────────────────────────────

def validate_output_directory(path: Path, project_name: str, overwrite: bool = False) -> ValidationResult:
    """Validate the output directory and check for conflicts."""
    result = ValidationResult()

    project_path = path / project_name

    # Check if target directory already exists
    if project_path.exists():
        if not overwrite:
            result.add_error(
                f"Directory '{project_path}' already exists. "
                "Use --overwrite to replace it, or choose a different name."
            )
        else:
            result.add_warning(
                f"Directory '{project_path}' exists and will be overwritten."
            )

    # Check parent directory exists and is writable
    if not path.exists():
        result.add_error(f"Output directory '{path}' does not exist.")
    elif not path.is_dir():
        result.add_error(f"'{path}' is not a directory.")

    # Windows long path check
    full_path_str = str(project_path.resolve())
    if len(full_path_str) > WINDOWS_MAX_PATH - 50:  # Leave room for nested files
        result.add_warning(
            f"Project path is {len(full_path_str)} characters long. "
            f"Windows has a {WINDOWS_MAX_PATH} character path limit. "
            "Deeply nested files may cause issues."
        )

    return result


# ── Config Validation ────────────────────────────────────────────

def validate_config(config: ProjectConfig) -> ValidationResult:
    """
    Validate the complete project configuration.
    Checks for invalid combinations and auto-corrects where safe.

    Returns a ValidationResult; the caller decides whether to
    proceed (warnings only) or abort (errors present).
    """
    result = ValidationResult()

    # ── Project name ──
    name_result = validate_project_name(config.name)
    result.errors.extend(name_result.errors)
    result.warnings.extend(name_result.warnings)

    # ── Output directory ──
    dir_result = validate_output_directory(config.output_dir, config.name, config.overwrite)
    result.errors.extend(dir_result.errors)
    result.warnings.extend(dir_result.warnings)

    # ── Microservices requires services list ──
    if config.is_microservices:
        if not config.services:
            result.add_error(
                "Microservices architecture requires at least one service. "
                "Use --services users,orders,payments to specify services."
            )
        else:
            # Validate each service name
            seen_services: set[str] = set()
            for i, service in enumerate(config.services):
                svc_result = validate_service_name(service, i)
                result.errors.extend(svc_result.errors)
                result.warnings.extend(svc_result.warnings)

                # Check for duplicate service names
                if service.lower() in seen_services:
                    result.add_error(
                        f"Duplicate service name '{service}'. "
                        "Each service must have a unique name."
                    )
                seen_services.add(service.lower())

            # Warn if only one service
            if len(config.services) == 1:
                result.add_warning(
                    "Only one service specified for microservices architecture. "
                    "Consider using --type drf for single-service projects."
                )

    # ── Monorepo only valid with microservices ──
    if config.monorepo and not config.is_microservices:
        result.add_warning(
            "--monorepo flag is ignored for non-microservices architecture."
        )

    # ── Template style only valid with DRF ──
    if config.is_microservices and config.template.value != "layered":
        result.add_warning(
            f"--template '{config.template.value}' is ignored for microservices. "
            "Each service uses the layered structure by default."
        )

    if config.is_modular_monolith and config.template.value != "layered":
        result.add_warning(
            f"--template '{config.template.value}' is ignored for modular-monolith. "
            "Modular monolith uses its dedicated domain/shared/infrastructure layout."
        )

    # ── Celery requires a broker ──
    if config.celery and not config.redis:
        result.add_warning(
            "Celery requires a message broker. Redis will be auto-enabled."
        )

    return result


def apply_auto_corrections(config: ProjectConfig) -> list[str]:
    """
    Apply safe auto-corrections to the config.
    Returns a list of messages describing what was changed.
    """
    corrections: list[str] = []

    # Auto-enable Redis when Celery is selected
    if config.celery and not config.redis:
        config.redis = True
        corrections.append("Auto-enabled Redis as Celery message broker.")

    # Auto-enable Docker when Postgres is selected (common dev pattern)
    # (only suggest, don't force)

    return corrections
