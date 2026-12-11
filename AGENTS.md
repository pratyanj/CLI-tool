---
description: Fast codebase navigation using the pre-indexed file memory map.
---

# Workspace Codebase Memory Rules

1. **Check `.agents/CODEBASE_MEMORY.md` first**: Before reading or searching files in `api_forge/` or `tests/`, read `.agents/CODEBASE_MEMORY.md` to locate exact files, classes, functions, and line ranges. Then read only the targeted line slices (`StartLine`/`EndLine`) needed.
2. **Keep `.agents/CODEBASE_MEMORY.md` up to date**: After adding, renaming, deleting, or significantly shifting functions/classes in `api_forge/` or `tests/`, run:
   ```bash
   python .agents/scripts/update_memory.py
   ```
   and update the top Architecture & Task Routing section if dispatch logic or capabilities changed. Keep `.agents/CODEBASE_MEMORY.md` under 8 KB.
3. **Tests**: Run `pytest` to verify CLI/generator changes.
