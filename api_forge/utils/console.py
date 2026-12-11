"""
Rich-powered console output utilities.

Provides a beautiful, consistent terminal experience with
banners, progress indicators, panels, and styled messages.
"""

from __future__ import annotations

from contextlib import contextmanager

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich.tree import Tree
from rich import box

# Global console instance
console = Console()


@contextmanager
def quiet_console(enabled: bool = True):
    """Temporarily silence Rich console output (for Python SDK / --json mode)."""
    prev = console.quiet
    if enabled:
        console.quiet = True
    try:
        yield
    finally:
        console.quiet = prev

# ── Brand Colors ─────────────────────────────────────────────────
BRAND_PRIMARY = "#7C3AED"       # Purple
BRAND_SECONDARY = "#06B6D4"     # Cyan
BRAND_SUCCESS = "#10B981"       # Emerald
BRAND_WARNING = "#F59E0B"       # Amber
BRAND_ERROR = "#EF4444"         # Red
BRAND_DIM = "#6B7280"           # Gray


ASCII_BANNER = r"""

█████╗ ██████╗ ██╗    ███████╗ ██████╗ ██████╗  ██████╗ ███████╗██████╗ 
██╔══██╗██╔══██╗██║    ██╔════╝██╔═══██╗██╔══██╗██╔════╝ ██╔════╝██╔══██╗
███████║██████╔╝██║    █████╗  ██║   ██║██████╔╝██║  ███╗█████╗  ██████╔╝
██╔══██║██╔═══╝ ██║    ██╔══╝  ██║   ██║██╔══██╗██║   ██║██╔══╝  ██╔══██╗
██║  ██║██║     ██║    ██║     ╚██████╔╝██║  ██║╚██████╔╝███████╗██║  ██║
╚═╝  ╚═╝╚═╝     ╚═╝    ╚═╝      ╚═════╝ ╚═╝  ╚═╝ ╚═════╝ ╚══════╝╚═╝  ╚═╝
                                                                                                                                                                                                                                                                        
"""


def print_banner():
    """Display the API Forger ASCII art banner."""
    banner_text = Text(ASCII_BANNER, style=f"bold {BRAND_PRIMARY}")
    subtitle = Text(
        "  Django Project Generator — Production-Ready Structures in Seconds\n",
        style=f"italic {BRAND_DIM}",
    )
    console.print(banner_text, justify="center")
    console.print(subtitle, justify="center")


def print_success(message: str):
    """Print a success message."""
    console.print(f"  [bold {BRAND_SUCCESS}]✓[/] {message}")


def print_error(message: str):
    """Print an error message."""
    console.print(f"  [bold {BRAND_ERROR}]✗[/] {message}")


def print_warning(message: str):
    """Print a warning message."""
    console.print(f"  [bold {BRAND_WARNING}]⚠[/] {message}")


def print_info(message: str):
    """Print an informational message."""
    console.print(f"  [bold {BRAND_SECONDARY}]ℹ[/] {message}")


def print_step(step: int, total: int, message: str):
    """Print a numbered step message."""
    console.print(
        f"\n  [bold {BRAND_PRIMARY}][{step}/{total}][/] {message}",
    )


def print_config_table(config_data: dict):
    """
    Print a styled table showing the project configuration.
    """
    table = Table(
        title="Project Configuration",
        box=box.ROUNDED,
        title_style=f"bold {BRAND_PRIMARY}",
        border_style=BRAND_DIM,
        padding=(0, 2),
    )
    table.add_column("Setting", style=f"bold {BRAND_SECONDARY}", min_width=16)
    table.add_column("Value", style="white", min_width=20)

    for key, value in config_data.items():
        # Color checkmarks and crosses
        if value == "✓":
            value_display = f"[{BRAND_SUCCESS}]✓ Enabled[/]"
        elif value == "✗":
            value_display = f"[{BRAND_DIM}]✗ Disabled[/]"
        else:
            value_display = str(value)
        table.add_row(key, value_display)

    console.print()
    console.print(table, justify="center")


def print_file_tree(root_name: str, files: list[str]):
    """
    Print a rich tree view of generated files.
    """
    tree = Tree(
        f"[bold {BRAND_PRIMARY}]📁 {root_name}[/]",
        guide_style=BRAND_DIM,
    )

    # Build tree from flat file paths
    nodes: dict[str, Tree] = {}

    for file_path in sorted(files):
        parts = file_path.replace("\\", "/").split("/")
        current_node = tree

        for i, part in enumerate(parts):
            node_key = "/".join(parts[: i + 1])
            if node_key not in nodes:
                is_file = i == len(parts) - 1
                if is_file:
                    icon = _get_file_icon(part)
                    node = current_node.add(f"{icon} [white]{part}[/]")
                else:
                    node = current_node.add(f"[bold {BRAND_SECONDARY}]📁 {part}[/]")
                nodes[node_key] = node
            current_node = nodes[node_key]

    console.print()
    console.print(tree)


def _get_file_icon(filename: str) -> str:
    """Return an emoji icon based on file extension."""
    ext = filename.rsplit(".", 1)[-1] if "." in filename else ""
    icons = {
        "py": "🐍",
        "txt": "📄",
        "md": "📝",
        "yml": "⚙️",
        "yaml": "⚙️",
        "toml": "⚙️",
        "env": "🔐",
        "json": "📋",
        "cfg": "⚙️",
        "ini": "⚙️",
        "gitignore": "🙈",
        "dockerignore": "🐳",
    }

    if filename == "Dockerfile":
        return "🐳"
    if filename == "Makefile":
        return "🔧"

    return icons.get(ext, "📄")


def print_quickstart_panel(project_name: str, has_docker: bool = False, requirements_file: str = "requirements.txt"):
    """
    Print a quick start guide panel after generation.
    """
    steps = [
        f"[bold]cd[/] {project_name}",
        "[bold]python[/] -m venv venv",
        "[bold]venv\\Scripts\\activate[/]    [dim]# Windows[/]",
        f"[bold]pip install[/] -r {requirements_file}",
        "[bold]python[/] manage.py migrate",
        "[bold]python[/] manage.py runserver",
    ]

    if has_docker:
        steps = [
            f"[bold]cd[/] {project_name}",
            "[bold]docker-compose[/] up --build",
        ]

    numbered = "\n".join(f"  [{BRAND_SECONDARY}]{i + 1}.[/] {s}" for i, s in enumerate(steps))

    panel = Panel(
        numbered,
        title=f"[bold {BRAND_SUCCESS}]🚀 Quick Start[/]",
        border_style=BRAND_SUCCESS,
        box=box.ROUNDED,
        padding=(1, 2),
    )
    console.print()
    console.print(panel)


def print_completion_message(project_name: str, files_count: int):
    """Print the final completion message."""
    console.print()
    console.print(
        Panel(
            f"  [bold {BRAND_SUCCESS}]Project '{project_name}' generated successfully![/]\n"
            f"  [{BRAND_DIM}]{files_count} files created[/]",
            border_style=BRAND_PRIMARY,
            box=box.DOUBLE,
            padding=(1, 2),
        )
    )
