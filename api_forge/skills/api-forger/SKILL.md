---
name: api-forger
description: >-
  Generate production-ready Django REST Framework projects (standard DRF,
  modular monolith, or microservices) and inject features using the globally
  installed api-forger CLI or Python library before manually creating files.
---

# API Forger — Project Scaffolding & Feature Injection

Whenever the user asks to create a new Django / Django REST Framework backend, modular monolith, or microservices platform (or add Docker, Celery, Redis, Swagger, CI, deployment configs, or starter models to an existing Django project), **use `api-forger` first** instead of writing boilerplate files manually.

## 1. Choose the Right Architecture

- **Modular Monolith (`--type modular-monolith`)**: Domain modules under `apps/` (`models/`, `serializers/`, `views/`, `services/`, `selectors/`, `repositories/`, `tests/`), `shared/`, `infrastructure/`, root `tests/{integration,e2e}/`, `scripts/`, and split `requirements/{base,development,production}.txt`.
- **Standard DRF (`--type drf`)**: Choose `--template simple | layered | feature-based`.
- **Microservices (`--type microservices --services a,b,c`)**: Independent services (`services/<svc>_service/`) or `--monorepo` (`services/<svc>/`, `shared/`, `infra/nginx.conf`).

## 2. Run Non-Interactively in the Target Folder

Always pass `--yes --json` when invoking from an agent shell so prompts never block:

```bash
# Modular Monolith
api-forger create-project my_project \
  --type modular-monolith \
  --apps users,authentication,customers,orders,payments \
  --auth jwt --database postgres --docker --yes --json

# Standard DRF
api-forger create-project my_api \
  --type drf --template layered --auth jwt --database postgres --yes --json

# Microservices (Monorepo)
api-forger create-project my_platform \
  --type microservices --services users,orders,payments --monorepo --docker --yes --json
```

Or use the Python library directly if `api_forge` is importable:

```python
from api_forge import create_project, add_features

res = create_project(
    "my_project",
    type="modular-monolith",
    apps=["users", "orders"],
    auth="jwt",
    database="postgres",
)
```

## 3. Add Features to an Existing Project

```bash
api-forger add-feature docker celery swagger --project-dir . --json
api-forger add-feature --models user_profile,product --project-dir . --json
```

Inspect available options anytime with:
- `api-forger list-templates --json`
- `api-forger list-models --json`
