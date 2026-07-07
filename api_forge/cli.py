"""
CLI Interface for API Forger.

Defines all commands, options, and the main entry point using Click.
The CLI validates inputs, builds a ProjectConfig, and dispatches
to the appropriate generator.
"""

from __future__ import annotations

import sys
from pathlib import Path

import click

from api_forge import __version__
from api_forge.config import (
    ArchitectureType,
    AuthType,
    DatabaseType,
    ProjectConfig,
    TemplateStyle,
)
from api_forge.utils.console import (
    console,
    print_banner,
    print_completion_message,
    print_config_table,
    print_error,
    print_file_tree,
    print_info,
    print_quickstart_panel,
    print_success,
    print_warning,
)
from api_forge.validators import (
    ValidationError,
    apply_auto_corrections,
    validate_config,
)


# ── CLI Group ────────────────────────────────────────────────────

@click.group()
@click.version_option(version=__version__, prog_name="api-forger")
def cli():
    """
    🛠️  API Forger — Django Project Generator

    Generate production-ready Django REST Framework project structures
    with a single command. Supports standard DRF and microservices
    architectures with optional features like JWT auth, Swagger,
    Celery, Docker, and more.
    """
    pass


# ── Create Project Command ───────────────────────────────────────

@cli.command("create-project")
@click.argument("name", required=False, default=None)
@click.option(
    "--type", "arch_type",
    type=click.Choice(["drf", "microservices"], case_sensitive=False),
    default="drf",
    show_default=True,
    help="Architecture type: standard DRF or microservices.",
)
@click.option(
    "--template",
    type=click.Choice(["simple", "layered", "feature-based"], case_sensitive=False),
    default="layered",
    show_default=True,
    help="DRF template style (ignored for microservices).",
)
@click.option(
    "--auth",
    type=click.Choice(["none", "session", "jwt"], case_sensitive=False),
    default="none",
    show_default=True,
    help="Authentication type to configure.",
)
@click.option(
    "--database", "--db",
    type=click.Choice(["sqlite", "postgres"], case_sensitive=False),
    default="sqlite",
    show_default=True,
    help="Database backend to configure.",
)
@click.option("--docker", is_flag=True, default=False, help="Generate Dockerfile and docker-compose.yml.")
@click.option("--swagger", is_flag=True, default=True, show_default=True, help="Include Swagger/OpenAPI documentation.")
@click.option("--no-swagger", is_flag=True, default=False, help="Disable Swagger/OpenAPI documentation.")
@click.option("--celery", is_flag=True, default=False, help="Include Celery for background task processing.")
@click.option("--redis", is_flag=True, default=False, help="Include Redis for caching and/or as Celery broker.")
@click.option("--github-actions", "github_actions", is_flag=True, default=False, help="Generate GitHub Actions CI/CD workflow.")
@click.option("--services", default=None, help="Comma-separated list of service names (for microservices).")
@click.option("--monorepo", is_flag=True, default=False, help="Use monorepo layout for microservices.")
@click.option(
    "--apps",
    default=None,
    help="Comma-separated list of custom app names (e.g., --apps users,products,orders).",
)
@click.option(
    "--models",
    default=None,
    help="Comma-separated pre-built model templates (e.g., --models user_profile,product,blog).",
)
@click.option(
    "--deploy",
    type=click.Choice(["none", "heroku", "railway", "render"], case_sensitive=False),
    default="none",
    show_default=True,
    help="Generate deployment configs for a cloud platform.",
)
@click.option(
    "--output-dir", "-o",
    type=click.Path(exists=True, file_okay=False, dir_okay=True, resolve_path=True),
    default=".",
    show_default=True,
    help="Directory where the project will be created.",
)
@click.option("--overwrite", is_flag=True, default=False, help="Overwrite existing project directory if it exists.")
@click.option("--dry-run", is_flag=True, default=False, help="Show what would be generated without creating any files.")
@click.option("--verbose", "-v", is_flag=True, default=False, help="Show detailed output for every file created.")
@click.option("--interactive", "-i", is_flag=True, default=False, help="Launch interactive setup wizard.")
def create_project(
    name: str | None,
    arch_type: str,
    template: str,
    auth: str,
    database: str,
    docker: bool,
    swagger: bool,
    no_swagger: bool,
    celery: bool,
    redis: bool,
    github_actions: bool,
    services: str | None,
    monorepo: bool,
    apps: str | None,
    models: str | None,
    deploy: str,
    output_dir: str,
    overwrite: bool,
    dry_run: bool,
    verbose: bool,
    interactive: bool,
):
    """
    Generate a new Django REST Framework project.

    NAME is the project name (must be a valid Python identifier).
    If NAME is omitted or --interactive is used, launches a guided wizard.

    \b
    Examples:
      api-forger create-project myshop --type drf --auth jwt --swagger
      api-forger create-project platform --type microservices --services users,orders,payments
      api-forger create-project shop --apps users,products --models user_profile,product --deploy heroku
      api-forger create-project --interactive
    """
    # ── Banner ──
    print_banner()

    # ── Interactive mode ──
    if interactive or name is None:
        from api_forge.interactive import run_interactive_wizard

        wizard_config = run_interactive_wizard()

        # Map wizard results to CLI parameters
        name = wizard_config["name"]
        arch_type = wizard_config["arch_type"]
        template = wizard_config["template"]
        auth = wizard_config["auth"]
        database = wizard_config["database"]
        docker = wizard_config.get("docker", False)
        swagger = wizard_config.get("swagger", True)
        celery = wizard_config.get("celery", False)
        redis = wizard_config.get("redis", False)
        github_actions = wizard_config.get("github_actions", False)
        services = wizard_config.get("services")
        monorepo = wizard_config.get("monorepo", False)
        apps = wizard_config.get("apps")
        deploy = wizard_config.get("deploy", "none")
        output_dir = wizard_config.get("output_dir", ".")
        no_swagger = False

    # ── Handle --no-swagger flag ──
    if no_swagger:
        swagger = False

    # ── Parse comma-separated lists ──
    services_list: list[str] = []
    if services:
        services_list = [s.strip() for s in services.split(",") if s.strip()]

    apps_list: list[str] = []
    if apps:
        apps_list = [a.strip() for a in apps.split(",") if a.strip()]

    models_list: list[str] = []
    if models:
        models_list = [m.strip() for m in models.split(",") if m.strip()]

    # ── Sanitize project name ──
    from api_forge.utils.naming import sanitize_name

    original_name = name
    sanitized = sanitize_name(name)
    if sanitized != name:
        print_warning(
            f"Project name '{name}' was sanitized to '{sanitized}' "
            "(valid Python identifier required)."
        )
        name = sanitized

    # ── Build config ──
    config = ProjectConfig(
        name=name,
        type=ArchitectureType(arch_type),
        template=TemplateStyle(template),
        auth=AuthType(auth),
        database=DatabaseType(database),
        docker=docker,
        swagger=swagger,
        celery=celery,
        redis=redis,
        github_actions=github_actions,
        services=services_list,
        monorepo=monorepo,
        apps=apps_list,
        models=models_list,
        deploy=deploy,
        output_dir=Path(output_dir),
        overwrite=overwrite,
        dry_run=dry_run,
        verbose=verbose,
    )

    # ── Auto-corrections ──
    corrections = apply_auto_corrections(config)
    for msg in corrections:
        print_info(msg)

    # ── Validate ──
    try:
        result = validate_config(config)

        # Show warnings
        for warning in result.warnings:
            print_warning(warning)

        # Abort on errors
        result.raise_if_invalid()

    except ValidationError as e:
        print_error(e.message)
        raise SystemExit(1)

    # ── Display config ──
    print_config_table(config.summary_dict())

    if dry_run:
        print_info("Dry run mode — no files will be created.\n")

    # ── Confirm ──
    if not dry_run:
        console.print()
        if not click.confirm(
            click.style("  Proceed with generation?", fg="white", bold=True),
            default=True,
        ):
            print_info("Aborted.")
            raise SystemExit(0)

    # ── Generate ──
    try:
        from api_forge.generators import get_generator

        generator = get_generator(config)
        tracker = generator.generate()

        # ── Summary ──
        relative_paths = tracker.get_relative_paths(config.project_dir)
        print_file_tree(config.name, relative_paths)
        print_completion_message(config.name, tracker.total_files)
        print_quickstart_panel(config.name, has_docker=config.docker)

    except Exception as e:
        print_error(f"Generation failed: {e}")
        if verbose:
            console.print_exception()
        raise SystemExit(1)


# ── List Templates Command ───────────────────────────────────────

@cli.command("list-templates")
def list_templates():
    """Show all available project templates and their descriptions."""
    from rich.table import Table
    from rich import box

    print_banner()

    table = Table(
        title="Available Templates",
        box=box.ROUNDED,
        border_style="#6B7280",
        title_style="bold #7C3AED",
        padding=(0, 2),
    )
    table.add_column("Type", style="bold #06B6D4", min_width=16)
    table.add_column("Template", style="bold white", min_width=16)
    table.add_column("Description", style="white", min_width=40)
    table.add_column("Best For", style="italic #6B7280", min_width=25)

    templates = [
        ("drf", "simple", "Flat app structure with basic files", "Small projects, MVPs"),
        ("drf", "layered", "Separated concerns (services, selectors, views)", "Professional APIs, teams"),
        ("drf", "feature-based", "Feature-organized modular structure", "Medium-large projects"),
        ("microservices", "independent", "One Django project per service", "Large distributed systems"),
        ("microservices", "monorepo", "All services in one repository", "Teams wanting shared code"),
    ]

    for t_type, t_name, t_desc, t_best in templates:
        table.add_row(t_type, t_name, t_desc, t_best)

    console.print()
    console.print(table, justify="center")
    console.print()


# ── List Model Templates Command ─────────────────────────────────

@cli.command("list-models")
def list_models():
    """Show all available pre-built model templates."""
    from rich.table import Table
    from rich import box
    from api_forge.features.model_templates import AVAILABLE_TEMPLATES

    print_banner()

    table = Table(
        title="Available Model Templates",
        box=box.ROUNDED,
        border_style="#6B7280",
        title_style="bold #7C3AED",
        padding=(0, 2),
    )
    table.add_column("Template", style="bold #06B6D4", min_width=20)
    table.add_column("App Name", style="bold white", min_width=16)
    table.add_column("Description", style="white", min_width=40)

    for name, info in AVAILABLE_TEMPLATES.items():
        table.add_row(name, info["app_name"], info["description"])

    console.print()
    console.print(table, justify="center")
    console.print()
    console.print(
        "  [dim]Usage: api-forger create-project myshop --models user_profile,product[/]",
        justify="center",
    )
    console.print()


# ── Add Feature Command ──────────────────────────────────────────

@cli.command("add-feature")
@click.argument("features", nargs=-1, required=True)
@click.option(
    "--project-dir", "-p",
    type=click.Path(exists=True, file_okay=False, dir_okay=True, resolve_path=True),
    default=".",
    show_default=True,
    help="Path to the existing project directory.",
)
@click.option(
    "--models",
    default=None,
    help="Comma-separated model template names to add (e.g., --models user_profile,product).",
)
def add_feature(features: tuple[str, ...], project_dir: str, models: str | None):
    """
    Add features to an existing API Forger project.

    FEATURES are one or more feature names to inject.

    \b
    Available features:
      docker           Dockerfile + docker-compose.yml
      celery           Celery background tasks + Redis broker
      swagger          Swagger/OpenAPI docs (drf-spectacular)
      github-actions   GitHub Actions CI workflow
      redis            Redis caching (django-redis)
      makefile         Dev automation Makefile
      deploy-heroku    Heroku deployment configs
      deploy-railway   Railway deployment configs
      deploy-render    Render deployment configs

    \b
    Examples:
      api-forger add-feature docker celery swagger
      api-forger add-feature deploy-heroku --project-dir ./myshop
      api-forger add-feature docker --models user_profile,product
    """
    from api_forge.features.injector import (
        FeatureInjector,
        INJECTABLE_FEATURES,
        DEPLOY_FEATURES,
    )

    print_banner()

    project_path = Path(project_dir)
    injector = FeatureInjector(project_path)

    # Validate project
    if not injector.detector.is_valid_project:
        print_error(
            f"'{project_path}' does not appear to be a Django project.\n"
            "  Expected manage.py and config/ directory."
        )
        raise SystemExit(1)

    print_info(f"Detected project at: {project_path}")
    info = injector.detector.info
    if info["existing_apps"]:
        print_info(f"Existing apps: {', '.join(info['existing_apps'])}")
    console.print()

    # Process each feature
    applied = 0
    for feature_name in features:
        feature_name = feature_name.lower().strip()

        if feature_name in INJECTABLE_FEATURES:
            method_name = INJECTABLE_FEATURES[feature_name]["method"]
            method = getattr(injector, method_name)
            if method():
                applied += 1

        elif feature_name in DEPLOY_FEATURES:
            platform = DEPLOY_FEATURES[feature_name]
            if injector.add_deployment(platform):
                applied += 1

        else:
            print_warning(
                f"Unknown feature: '{feature_name}'. "
                f"Available: {', '.join(list(INJECTABLE_FEATURES) + list(DEPLOY_FEATURES))}"
            )

    # Model templates
    if models:
        template_names = [m.strip() for m in models.split(",") if m.strip()]
        if injector.add_model_templates(template_names):
            applied += 1

    # Summary
    console.print()
    if applied > 0:
        from api_forge.utils.console import BRAND_SUCCESS
        console.print(
            f"  [bold {BRAND_SUCCESS}]✓ {applied} feature(s) added successfully![/]"
        )
    else:
        print_info("No new features were added (already present or skipped).")
    console.print()


# ── List Plugins Command ─────────────────────────────────────────

@cli.command("list-plugins")
def list_plugins():
    """Show installed community plugins."""
    from rich.table import Table
    from rich import box
    from api_forge.plugins import get_plugin_manager

    print_banner()

    manager = get_plugin_manager()
    all_plugins = manager.get_all_discovered()

    if not all_plugins:
        console.print(
            "  [dim]No plugins installed.[/]\n"
            "  [dim]Plugins extend API Forger with custom generators, features, and model templates.[/]\n"
            "  [dim]Install plugins via pip and they'll be auto-discovered.[/]\n",
        )
        console.print(
            "  [dim]Plugin entry point groups:[/]\n"
            "  [dim]  • api_forger.generators    — Custom architecture generators[/]\n"
            "  [dim]  • api_forger.features      — Custom feature injectors[/]\n"
            "  [dim]  • api_forger.model_templates — Custom domain model templates[/]\n",
        )
        return

    table = Table(
        title="Installed Plugins",
        box=box.ROUNDED,
        border_style="#6B7280",
        title_style="bold #7C3AED",
        padding=(0, 2),
    )
    table.add_column("Name", style="bold #06B6D4", min_width=20)
    table.add_column("Group", style="white", min_width=30)
    table.add_column("Module", style="italic #6B7280", min_width=30)

    for plugin in all_plugins:
        group_label = plugin.group.replace("api_forger.", "")
        table.add_row(plugin.name, group_label, plugin.module)

    console.print()
    console.print(table, justify="center")
    console.print()


# ── Entry Point ──────────────────────────────────────────────────

if __name__ == "__main__":
    cli()
