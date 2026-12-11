"""
Interactive mode — Rich-powered guided project setup wizard.

When `api-forger create-project` is run without a NAME argument,
this module launches an interactive wizard that guides the user
through every configuration option with beautiful Rich prompts.
"""

from __future__ import annotations

from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt, Confirm
from rich.text import Text
from rich import box

from api_forge.config import ArchitectureType, AuthType, DatabaseType, TemplateStyle
from api_forge.utils.console import (
    BRAND_PRIMARY,
    BRAND_SECONDARY,
    BRAND_SUCCESS,
    BRAND_WARNING,
    BRAND_ERROR,
    BRAND_DIM,
)
from api_forge.validators import validate_project_name, validate_service_name

console = Console()


def run_interactive_wizard() -> dict:
    """
    Run the interactive project setup wizard.

    Returns a dictionary of configuration values that can be passed
    to ProjectConfig.
    """
    config = {}

    _print_wizard_header()

    # ── Step 1: Project Name ──
    config["name"] = _ask_project_name()

    # ── Step 2: Architecture Type ──
    config["arch_type"] = _ask_architecture()

    # ── Step 3: Template Style (DRF only) ──
    if config["arch_type"] == "drf":
        config["template"] = _ask_template_style()
    else:
        config["template"] = "layered"

    # ── Step 4: Microservices Config ──
    if config["arch_type"] == "microservices":
        config["services"] = _ask_services()
        config["monorepo"] = _ask_monorepo()
    else:
        config["services"] = None
        config["monorepo"] = False

    # ── Step 5: Custom Apps (DRF & Modular Monolith) ──
    if config["arch_type"] in ("drf", "modular-monolith"):
        config["apps"] = _ask_custom_apps()
    else:
        config["apps"] = None

    # ── Step 6: Authentication ──
    config["auth"] = _ask_auth()

    # ── Step 7: Database ──
    config["database"] = _ask_database()

    # ── Step 8: Optional Features ──
    features = _ask_features()
    config.update(features)

    # ── Step 9: Deployment ──
    config["deploy"] = _ask_deployment()

    # ── Step 10: Output Directory ──
    config["output_dir"] = _ask_output_dir()

    return config


# ── Wizard Header ────────────────────────────────────────────────


def _print_wizard_header():
    """Print the interactive wizard header."""
    panel = Panel(
        Text.from_markup(
            f"[bold {BRAND_PRIMARY}]Interactive Project Setup[/]\n\n"
            f"[{BRAND_DIM}]Answer the following questions to configure your project.\n"
            f"Press [bold]Enter[/bold] to accept defaults shown in [brackets].[/]"
        ),
        box=box.DOUBLE,
        border_style=BRAND_PRIMARY,
        padding=(1, 3),
    )
    console.print(panel)
    console.print()


# ── Question Helpers ─────────────────────────────────────────────


def _styled_prompt(label: str, step: int, total: int = 10) -> str:
    """Create a styled prompt label with step number."""
    return f"  [{BRAND_PRIMARY}][{step}/{total}][/] [bold white]{label}[/]"


def _ask_project_name() -> str:
    """Ask for and validate the project name."""
    while True:
        name = Prompt.ask(
            _styled_prompt("Project name", 1),
            default="my_project",
            console=console,
        )
        result = validate_project_name(name)

        if result.is_valid:
            for warning in result.warnings:
                console.print(f"       [{BRAND_WARNING}]⚠ {warning}[/]")
            return name
        else:
            for error in result.errors:
                console.print(f"       [{BRAND_ERROR}]✗ {error}[/]")
            console.print(f"       [{BRAND_DIM}]Please try a different name.[/]")


def _ask_architecture() -> str:
    """Ask which architecture type to use."""
    console.print()
    console.print(f"  [{BRAND_DIM}]Architecture types:[/]")
    console.print(f"    [{BRAND_SECONDARY}]drf[/]               Standard Django REST Framework project")
    console.print(f"    [{BRAND_SECONDARY}]modular-monolith[/]  Domain modules + shared/ + infrastructure/ + split reqs")
    console.print(f"    [{BRAND_SECONDARY}]microservices[/]     Multiple independent Django services")
    console.print()

    return Prompt.ask(
        _styled_prompt("Architecture type", 2),
        choices=["drf", "modular-monolith", "microservices"],
        default="drf",
        console=console,
    )


def _ask_template_style() -> str:
    """Ask which DRF template style to use."""
    console.print()
    console.print(f"  [{BRAND_DIM}]Template styles:[/]")
    console.print(f"    [{BRAND_SECONDARY}]simple[/]         Flat app structure — great for MVPs")
    console.print(f"    [{BRAND_SECONDARY}]layered[/]        Separated concerns (services, selectors) — professional APIs")
    console.print(f"    [{BRAND_SECONDARY}]feature-based[/]  Modular with shared common app — medium-large projects")
    console.print()

    return Prompt.ask(
        _styled_prompt("Template style", 3),
        choices=["simple", "layered", "feature-based"],
        default="layered",
        console=console,
    )


def _ask_services() -> str:
    """Ask for microservices names."""
    console.print()
    console.print(f"  [{BRAND_DIM}]Enter service names separated by commas.[/]")
    console.print(f"  [{BRAND_DIM}]Example: users,orders,payments,notifications[/]")
    console.print()

    while True:
        services_str = Prompt.ask(
            _styled_prompt("Service names", 4),
            default="users,orders",
            console=console,
        )
        services = [s.strip() for s in services_str.split(",") if s.strip()]

        if not services:
            console.print(f"       [{BRAND_ERROR}]✗ At least one service is required.[/]")
            continue

        # Validate each service name
        all_valid = True
        for i, svc in enumerate(services):
            result = validate_service_name(svc, i)
            if not result.is_valid:
                for err in result.errors:
                    console.print(f"       [{BRAND_ERROR}]✗ {err}[/]")
                all_valid = False

        if all_valid:
            return services_str

        console.print(f"       [{BRAND_DIM}]Please fix the invalid service names.[/]")


def _ask_monorepo() -> bool:
    """Ask whether to use monorepo layout."""
    console.print()
    console.print(f"  [{BRAND_DIM}]Monorepo: all services in one repo with shared code package.[/]")
    console.print(f"  [{BRAND_DIM}]Independent: each service is a standalone Django project.[/]")
    console.print()

    return Confirm.ask(
        _styled_prompt("Use monorepo layout?", 4),
        default=False,
        console=console,
    )


def _ask_custom_apps() -> str | None:
    """Ask if user wants custom app names instead of default 'core'."""
    console.print()
    use_custom = Confirm.ask(
        _styled_prompt("Define custom app names? (default: 'core')", 5),
        default=False,
        console=console,
    )

    if not use_custom:
        return None

    console.print(f"  [{BRAND_DIM}]Enter app names separated by commas.[/]")
    console.print(f"  [{BRAND_DIM}]Example: users,products,orders,payments[/]")

    apps_str = Prompt.ask(
        f"       [{BRAND_SECONDARY}]App names[/]",
        default="users,products",
        console=console,
    )
    return apps_str


def _ask_auth() -> str:
    """Ask which authentication type to use."""
    console.print()
    console.print(f"  [{BRAND_DIM}]Authentication types:[/]")
    console.print(f"    [{BRAND_SECONDARY}]none[/]     No auth configured")
    console.print(f"    [{BRAND_SECONDARY}]session[/]  Django session authentication")
    console.print(f"    [{BRAND_SECONDARY}]jwt[/]      JSON Web Token authentication (SimpleJWT)")
    console.print()

    return Prompt.ask(
        _styled_prompt("Authentication", 6),
        choices=["none", "session", "jwt"],
        default="none",
        console=console,
    )


def _ask_database() -> str:
    """Ask which database to use."""
    console.print()
    console.print(f"  [{BRAND_DIM}]Database options:[/]")
    console.print(f"    [{BRAND_SECONDARY}]sqlite[/]    SQLite — zero config, great for development")
    console.print(f"    [{BRAND_SECONDARY}]postgres[/]  PostgreSQL — production-ready, robust")
    console.print()

    return Prompt.ask(
        _styled_prompt("Database", 7),
        choices=["sqlite", "postgres"],
        default="sqlite",
        console=console,
    )


def _ask_features() -> dict:
    """Ask which optional features to enable."""
    console.print()
    panel = Panel(
        Text.from_markup(
            f"[{BRAND_DIM}]Select optional features to include in your project.\n"
            f"Answer yes/no for each feature.[/]"
        ),
        title=f"[bold {BRAND_SECONDARY}]Optional Features[/]",
        box=box.ROUNDED,
        border_style=BRAND_DIM,
        padding=(0, 2),
    )
    console.print(panel)
    console.print()

    features = {}

    feature_list = [
        ("swagger", "Swagger/OpenAPI docs", True, "API documentation at /api/docs/"),
        ("docker", "Docker support", False, "Dockerfile + docker-compose.yml"),
        ("celery", "Celery background tasks", False, "Async task processing with Redis"),
        ("redis", "Redis caching", False, "In-memory cache + session store"),
        ("github_actions", "GitHub Actions CI", False, "Automated testing on push/PR"),
    ]

    for key, label, default, description in feature_list:
        hint = f"[{BRAND_DIM}]({description})[/]"
        features[key] = Confirm.ask(
            f"  [{BRAND_PRIMARY}]•[/] [bold white]{label}[/] {hint}",
            default=default,
            console=console,
        )

    return features


def _ask_deployment() -> str:
    """Ask which deployment platform to configure."""
    console.print()
    console.print(f"  [{BRAND_DIM}]Deployment config options:[/]")
    console.print(f"    [{BRAND_SECONDARY}]none[/]     No deployment config")
    console.print(f"    [{BRAND_SECONDARY}]heroku[/]   Procfile, runtime.txt, app.json")
    console.print(f"    [{BRAND_SECONDARY}]railway[/]  railway.toml configuration")
    console.print(f"    [{BRAND_SECONDARY}]render[/]   render.yaml blueprint")
    console.print()

    return Prompt.ask(
        _styled_prompt("Deployment target", 9),
        choices=["none", "heroku", "railway", "render"],
        default="none",
        console=console,
    )


def _ask_output_dir() -> str:
    """Ask for the output directory."""
    console.print()
    return Prompt.ask(
        _styled_prompt("Output directory", 10),
        default=".",
        console=console,
    )
