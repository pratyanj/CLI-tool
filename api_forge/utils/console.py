"""
Rich-powered console output utilities.

Provides a beautiful, consistent terminal experience with
banners, progress indicators, panels, and styled messages.
"""

from __future__ import annotations

from contextlib import contextmanager
import sys

import click
from rich.console import Console
from rich.live import Live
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


def _read_nav_key() -> str:
    """Read a single navigation key across Windows and Unix terminals."""
    if sys.platform == "win32":
        import msvcrt

        ch = msvcrt.getwch()
        if ch in ("\x00", "\xe0"):
            code = msvcrt.getwch()
            return {"H": "UP", "P": "DOWN"}.get(code, "")
        if ch == "\x1b":
            return "ESC"
        if ch in ("\r", "\n"):
            return "ENTER"
        if ch == "\x03":
            raise KeyboardInterrupt
        return ch

    import termios
    import tty

    fd = sys.stdin.fileno()
    old = termios.tcgetattr(fd)
    try:
        tty.setraw(fd)
        ch = sys.stdin.read(1)
        if ch == "\x1b":
            nxt = sys.stdin.read(1)
            if nxt == "[":
                code = sys.stdin.read(1)
                return {"A": "UP", "B": "DOWN"}.get(code, "")
            return "ESC"
        if ch in ("\r", "\n"):
            return "ENTER"
        if ch == "\x03":
            raise KeyboardInterrupt
        return ch
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old)


def select_option(title: str, options: list[tuple[str, str, str]]) -> str | None:
    """
    Interactive single-select menu supporting Up/Down arrows, number keys, or text input.

    Args:
        title: Menu header text.
        options: List of (key, label, description) tuples.

    Returns:
        Selected key, or None if cancelled.
    """
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        console.print(f"\n  [bold {BRAND_PRIMARY}]{title}[/]\n")
        for idx, (key, label, desc) in enumerate(options, 1):
            console.print(f"    [{BRAND_SECONDARY}]{idx}.[/] [bold white]{label}[/] [{BRAND_DIM}]({desc})[/]")
        console.print()
        choice = click.prompt("  Select option (number or name)", default="1").strip().lower()
        if choice.isdigit():
            idx = int(choice) - 1
            if 0 <= idx < len(options):
                return options[idx][0]
        for key, label, _ in options:
            if choice in (key.lower(), label.lower()):
                return key
        return None

    selected = 0

    def render_menu() -> Panel:
        lines: list[str] = []
        for idx, (_, label, desc) in enumerate(options):
            num = f"{idx + 1}."
            if idx == selected:
                lines.append(
                    f"  [bold {BRAND_SECONDARY}]❯ {num}[/] [bold white]{label}[/]  [{BRAND_DIM}]{desc}[/]"
                )
            else:
                lines.append(f"    [{BRAND_DIM}]{num}[/] [white]{label}[/]  [{BRAND_DIM}]{desc}[/]")
        lines.append("")
        lines.append(f"  [{BRAND_DIM}]↑/↓ Move • 1-{len(options)} Quick pick • Enter Confirm • q Cancel[/]")
        return Panel(
            Text.from_markup("\n".join(lines)),
            title=f"[bold {BRAND_PRIMARY}]{title}[/]",
            border_style=BRAND_PRIMARY,
            box=box.ROUNDED,
            padding=(1, 2),
        )

    console.print()
    with Live(render_menu(), console=console, refresh_per_second=20, transient=True) as live:
        while True:
            key = _read_nav_key()
            if key in ("UP", "k", "K"):
                selected = (selected - 1) % len(options)
                live.update(render_menu())
            elif key in ("DOWN", "j", "J"):
                selected = (selected + 1) % len(options)
                live.update(render_menu())
            elif key == "ENTER":
                return options[selected][0]
            elif key in ("ESC", "q", "Q"):
                return None
            elif key.isdigit():
                idx = int(key) - 1
                if 0 <= idx < len(options):
                    return options[idx][0]
