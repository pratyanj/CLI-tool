"""
Public Python Library / SDK interface for API Forger.

Enables programmatic project scaffolding and feature injection without
invoking Click or interactive prompts:

    from api_forge import create_project, add_features, list_templates, list_models

    result = create_project(
        "my_platform",
        type="modular-monolith",
        apps=["users", "orders", "payments"],
        auth="jwt",
        database="postgres",
    )
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from api_forge.config import (
    ArchitectureType,
    AuthType,
    DatabaseType,
    ProjectConfig,
    TemplateStyle,
)
from api_forge.utils.console import quiet_console
from api_forge.utils.naming import sanitize_name
from api_forge.validators import ValidationError, apply_auto_corrections, validate_config

TEMPLATE_CATALOG: list[dict[str, str]] = [
    {
        "type": "drf",
        "template": "simple",
        "description": "Flat app structure with basic files",
        "best_for": "Small projects, MVPs",
    },
    {
        "type": "drf",
        "template": "layered",
        "description": "Separated concerns (services, selectors, views)",
        "best_for": "Professional APIs, teams",
    },
    {
        "type": "drf",
        "template": "feature-based",
        "description": "Feature-organized modular structure",
        "best_for": "Medium-large projects",
    },
    {
        "type": "modular-monolith",
        "template": "clean",
        "description": "Domain modules + shared/ + infrastructure/ + split reqs",
        "best_for": "Scalable domain monoliths",
    },
    {
        "type": "microservices",
        "template": "independent",
        "description": "One Django project per service",
        "best_for": "Large distributed systems",
    },
    {
        "type": "microservices",
        "template": "monorepo",
        "description": "All services in one repository",
        "best_for": "Teams wanting shared code",
    },
]


@dataclass
class GenerationResult:
    """Structured result returned by `create_project()`."""

    project_name: str
    project_dir: Path
    architecture: str
    files_created: list[str]
    total_files: int
    warnings: list[str] = field(default_factory=list)
    corrections: list[str] = field(default_factory=list)
    dry_run: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": "ok",
            "project_name": self.project_name,
            "project_dir": str(self.project_dir),
            "architecture": self.architecture,
            "total_files": self.total_files,
            "files_created": self.files_created,
            "warnings": self.warnings,
            "corrections": self.corrections,
            "dry_run": self.dry_run,
        }


@dataclass
class FeatureInjectionResult:
    """Structured result returned by `add_features()`."""

    project_dir: Path
    applied: int
    changes: list[str] = field(default_factory=list)
    skipped_or_unknown: list[str] = field(default_factory=list)
    existing_apps: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": "ok",
            "project_dir": str(self.project_dir),
            "applied": self.applied,
            "changes": self.changes,
            "skipped_or_unknown": self.skipped_or_unknown,
            "existing_apps": self.existing_apps,
        }


def list_templates() -> list[dict[str, str]]:
    """Return available architecture and template definitions."""
    return [dict(item) for item in TEMPLATE_CATALOG]


def list_models() -> dict[str, dict[str, str]]:
    """Return available pre-built model template definitions."""
    from api_forge.features.model_templates import AVAILABLE_TEMPLATES

    return {k: dict(v) for k, v in AVAILABLE_TEMPLATES.items()}


def create_project(
    name: str,
    *,
    type: str | ArchitectureType = ArchitectureType.DRF,
    template: str | TemplateStyle = TemplateStyle.LAYERED,
    auth: str | AuthType = AuthType.NONE,
    database: str | DatabaseType = DatabaseType.SQLITE,
    docker: bool = False,
    swagger: bool = True,
    celery: bool = False,
    redis: bool = False,
    github_actions: bool = False,
    services: list[str] | None = None,
    monorepo: bool = False,
    apps: list[str] | None = None,
    models: list[str] | None = None,
    deploy: str = "none",
    output_dir: str | Path = ".",
    overwrite: bool = False,
    dry_run: bool = False,
    verbose: bool = False,
    sanitize: bool = True,
    quiet: bool = True,
) -> GenerationResult:
    """
    Programmatically generate an API Forger project.

    Raises:
        ValidationError: If configuration validation fails.
    """
    from api_forge.generators import get_generator

    project_name = sanitize_name(name) if sanitize else name
    config = ProjectConfig(
        name=project_name,
        type=ArchitectureType(type),
        template=TemplateStyle(template),
        auth=AuthType(auth),
        database=DatabaseType(database),
        docker=docker,
        swagger=swagger,
        celery=celery,
        redis=redis,
        github_actions=github_actions,
        services=list(services or []),
        monorepo=monorepo,
        apps=list(apps or []),
        models=list(models or []),
        deploy=deploy,
        output_dir=Path(output_dir).resolve(),
        overwrite=overwrite,
        dry_run=dry_run,
        verbose=verbose,
    )

    corrections = apply_auto_corrections(config)
    validation = validate_config(config)
    validation.raise_if_invalid()

    with quiet_console(quiet):
        generator = get_generator(config)
        tracker = generator.generate()

    rel_paths = tracker.get_relative_paths(config.project_dir)
    return GenerationResult(
        project_name=config.name,
        project_dir=config.project_dir,
        architecture=config.type.value,
        files_created=rel_paths,
        total_files=tracker.total_files,
        warnings=list(validation.warnings),
        corrections=corrections,
        dry_run=dry_run,
    )


def add_features(
    project_dir: str | Path = ".",
    *,
    features: list[str] | tuple[str, ...] = (),
    models: list[str] | tuple[str, ...] = (),
    quiet: bool = True,
) -> FeatureInjectionResult:
    """
    Programmatically inject features or model templates into an existing project.

    Raises:
        ValidationError: If project_dir is not a valid Django project.
    """
    from api_forge.features.injector import (
        DEPLOY_FEATURES,
        INJECTABLE_FEATURES,
        FeatureInjector,
    )

    project_path = Path(project_dir).resolve()
    injector = FeatureInjector(project_path)

    if not injector.detector.is_valid_project:
        raise ValidationError(
            f"'{project_path}' does not appear to be a Django project. "
            "Expected manage.py and config/ directory."
        )

    applied = 0
    skipped: list[str] = []

    with quiet_console(quiet):
        for raw_name in features:
            feature_name = raw_name.lower().strip()
            if feature_name in INJECTABLE_FEATURES:
                method = getattr(injector, INJECTABLE_FEATURES[feature_name]["method"])
                if method():
                    applied += 1
                else:
                    skipped.append(feature_name)
            elif feature_name in DEPLOY_FEATURES:
                if injector.add_deployment(DEPLOY_FEATURES[feature_name]):
                    applied += 1
                else:
                    skipped.append(feature_name)
            else:
                skipped.append(feature_name)

        if models and injector.add_model_templates(list(models)):
            applied += 1

    return FeatureInjectionResult(
        project_dir=project_path,
        applied=applied,
        changes=list(injector.changes),
        skipped_or_unknown=skipped,
        existing_apps=list(injector.detector.info.get("existing_apps", [])),
    )
