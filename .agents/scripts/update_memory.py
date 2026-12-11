"""Refresh the AST symbol & line-range index in .agents/CODEBASE_MEMORY.md."""

from __future__ import annotations

import ast
from pathlib import Path

START_MARKER = "<!-- AST_INDEX_START -->"
END_MARKER = "<!-- AST_INDEX_END -->"
MAX_RECOMMENDED_BYTES = 7800


def _format_symbol(node: ast.AST, include_methods: bool = True, rel: str = "") -> str | None:
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        if rel in ("interactive.py", "utils/console.py") and (
            node.name.startswith("_") or (rel == "utils/console.py" and node.name.startswith("print_"))
        ):
            return None
        return f"{node.name}:{node.lineno}"
    if isinstance(node, ast.ClassDef):
        if not include_methods:
            return node.name
        header = f"{node.name}:{node.lineno}"
        methods = [
            f"{m.name}:{m.lineno}"
            for m in node.body
            if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef))
            and m.name != "__init__"
            and not (rel == "features/makefile.py" and (m.name.endswith("_target") or m.name == "_header"))
            and not (rel == "generators/modular_monolith.py" and m.name.startswith("_domain_"))
            and not (rel == "generators/drf/layered.py" and m.name.startswith("_write_layered_"))
            and not (rel == "generators/base.py" and m.name.startswith(("_write_app_", "_build_")))
        ]
        if methods:
            return f"{header}[{','.join(methods)}]"
        return header
    if isinstance(node, ast.Assign):
        names = [
            t.id
            for t in node.targets
            if isinstance(t, ast.Name) and t.id.isupper() and not t.id.startswith("BRAND_") and t.id != "ASCII_BANNER"
        ]
        if names:
            return ",".join(f"{n}:{node.lineno}" for n in names)
    return None


def _summarize_dir(root: Path, rel_dir: str, include_methods: bool = True) -> list[str]:
    target = root / rel_dir
    lines: list[str] = []
    for path in sorted(target.rglob("*.py")):
        if "__pycache__" in path.parts:
            continue
        src = path.read_text(encoding="utf-8")
        line_count = len(src.splitlines())
        tree = ast.parse(src)
        rel = path.relative_to(target).as_posix()
        items: list[str] = []
        for node in tree.body:
            if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef, ast.Assign)):
                formatted = _format_symbol(node, include_methods=include_methods, rel=rel)
                if formatted:
                    items.append(formatted)
        if items:
            if rel == "interactive.py":
                items.append("_ask_*prompts:90-334")
            lines.append(f"- {rel} ({line_count}L): {'; '.join(items)}")
        elif rel == "utils/console.py":
            lines.append(f"- {rel} ({line_count}L): print_*helpers:41-222; quiet_console:20")
        elif path.name != "__init__.py" and line_count > 10:
            lines.append(f"- {rel} ({line_count}L)")
    return lines


def build_index(root: Path) -> str:
    sections = [
        "### `api_forge/` Symbol Index",
        "",
        *_summarize_dir(root, "api_forge", include_methods=True),
        "",
        "### `tests/` Symbol Index",
        "",
        *_summarize_dir(root, "tests", include_methods=False),
    ]
    return "\n".join(sections)


def update_memory_file(root: Path) -> int:
    memory_path = root / ".agents" / "CODEBASE_MEMORY.md"
    content = memory_path.read_text(encoding="utf-8")
    if START_MARKER not in content or END_MARKER not in content:
        raise ValueError(f"Missing {START_MARKER} / {END_MARKER} in {memory_path}")

    prefix = content.split(START_MARKER, 1)[0]
    suffix = content.split(END_MARKER, 1)[1]
    new_index = build_index(root)
    updated = f"{prefix}{START_MARKER}\n{new_index}\n{END_MARKER}{suffix}"
    memory_path.write_text(updated, encoding="utf-8")

    size = memory_path.stat().st_size
    print(f"Updated {memory_path.relative_to(root)} ({size} bytes)")
    if size > MAX_RECOMMENDED_BYTES:
        print(f"WARNING: Size {size}B exceeds recommended {MAX_RECOMMENDED_BYTES}B single-read budget.")
    return size


if __name__ == "__main__":
    repo_root = Path(__file__).resolve().parents[2]
    update_memory_file(repo_root)
