"""
File and directory operation utilities.

Handles all filesystem interactions: creating directories,
rendering Jinja2 templates to files, and tracking created files.
"""

from __future__ import annotations

import shutil
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, TemplateError

from api_forge.utils.console import print_error, print_success, print_warning


# ── Template Engine Setup ────────────────────────────────────────

# Path to the templates directory (relative to this file)
TEMPLATES_DIR = Path(__file__).parent.parent / "templates"


def get_template_env() -> Environment:
    """
    Create and return a Jinja2 template environment.

    Uses the `templates/` directory as the root for template loading.
    Configures:
     - trim_blocks / lstrip_blocks to keep generated code clean
     - undefined = StrictUndefined so missing variables cause errors, not silent bugs
    """
    from jinja2 import StrictUndefined

    return Environment(
        loader=FileSystemLoader(str(TEMPLATES_DIR)),
        trim_blocks=True,
        lstrip_blocks=True,
        keep_trailing_newline=True,
        undefined=StrictUndefined,
    )


# ── File Tracking ────────────────────────────────────────────────

class FileTracker:
    """
    Tracks all files and directories created during generation.

    Used for:
     - Displaying a file tree summary
     - Rolling back on failure
     - Dry-run mode (log without creating)
    """

    def __init__(self):
        self.created_files: list[str] = []
        self.created_dirs: list[str] = []

    @property
    def total_files(self) -> int:
        return len(self.created_files)

    def add_file(self, path: str):
        self.created_files.append(path)

    def add_dir(self, path: str):
        self.created_dirs.append(path)

    def get_relative_paths(self, root: Path) -> list[str]:
        """Return all file paths relative to the project root."""
        result = []
        for f in self.created_files:
            try:
                result.append(str(Path(f).relative_to(root)))
            except ValueError:
                result.append(f)
        return result


# ── Directory Operations ─────────────────────────────────────────

def create_directory(path: Path, tracker: FileTracker | None = None, dry_run: bool = False, verbose: bool = False) -> Path:
    """
    Create a directory (and parents) if it doesn't exist.

    Args:
        path: Directory path to create.
        tracker: Optional FileTracker to record the creation.
        dry_run: If True, log but don't create.
        verbose: If True, print the creation.

    Returns:
        The created directory path.
    """
    if dry_run:
        if verbose:
            print_warning(f"[dry-run] Would create directory: {path}")
        if tracker:
            tracker.add_dir(str(path))
        return path

    path.mkdir(parents=True, exist_ok=True)

    if tracker:
        tracker.add_dir(str(path))
    if verbose:
        print_success(f"Created directory: {path}")

    return path


def create_file(
    path: Path,
    content: str,
    tracker: FileTracker | None = None,
    dry_run: bool = False,
    verbose: bool = False,
) -> Path:
    """
    Create a file with the given content.

    Creates parent directories automatically if needed.

    Args:
        path: File path to create.
        content: File content.
        tracker: Optional FileTracker to record the creation.
        dry_run: If True, log but don't create.
        verbose: If True, print the creation.

    Returns:
        The created file path.
    """
    if dry_run:
        if verbose:
            print_warning(f"[dry-run] Would create file: {path}")
        if tracker:
            tracker.add_file(str(path))
        return path

    # Ensure parent directory exists
    path.parent.mkdir(parents=True, exist_ok=True)

    path.write_text(content, encoding="utf-8")

    if tracker:
        tracker.add_file(str(path))
    if verbose:
        print_success(f"Created file: {path}")

    return path


def render_template(
    template_path: str,
    context: dict,
    output_path: Path,
    tracker: FileTracker | None = None,
    dry_run: bool = False,
    verbose: bool = False,
) -> Path:
    """
    Render a Jinja2 template and write the result to a file.

    Args:
        template_path: Path relative to the templates directory (e.g., 'common/manage.py.j2').
        context: Template variables.
        output_path: Where to write the rendered output.
        tracker: Optional FileTracker.
        dry_run: If True, log but don't write.
        verbose: If True, print the creation.

    Returns:
        The output file path.

    Raises:
        TemplateError: If rendering fails.
    """
    env = get_template_env()

    try:
        template = env.get_template(template_path)
        rendered = template.render(**context)
    except TemplateError as e:
        print_error(f"Template rendering failed for '{template_path}': {e}")
        raise

    return create_file(output_path, rendered, tracker=tracker, dry_run=dry_run, verbose=verbose)


def remove_directory(path: Path):
    """
    Safely remove a directory tree.
    Used for cleanup on error or overwrite.
    """
    if path.exists() and path.is_dir():
        shutil.rmtree(path)


def ensure_init_file(
    directory: Path,
    tracker: FileTracker | None = None,
    dry_run: bool = False,
    verbose: bool = False,
):
    """
    Ensure an __init__.py file exists in the given directory.
    Creates an empty one if it doesn't exist.
    """
    init_file = directory / "__init__.py"
    if not init_file.exists() or dry_run:
        create_file(init_file, "", tracker=tracker, dry_run=dry_run, verbose=verbose)
