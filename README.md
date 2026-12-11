# API Forger 🛠️

**API Forger** is a Python **library and global CLI tool** that generates production-ready Django REST Framework (DRF) project structures in a single command or Python call.

Install it once on your machine and use `api-forger` (or `import api_forge`) in **any folder**—both manually and from AI coding agents—for **Modular Monolith**, **Standard DRF**, and **Microservices** architectures.

---

## 🚀 Getting Started

### Prerequisites

- Python `>= 3.10`

### One-Command Global Installation (No Repo Clone Needed)

Install `api-forger` globally so it is available in **any folder** on your PC:

```bash
# Using uv (recommended — installs global CLI on PATH)
uv tool install git+https://github.com/pratyanj/CLI-tool.git

# Or using pipx
pipx install git+https://github.com/pratyanj/CLI-tool.git

# Or install as both a Python library + global CLI in your system/active Python
pip install git+https://github.com/pratyanj/CLI-tool.git
```

*(Once published to PyPI, you can also install via `pip install api-forger` or `uv tool install api-forger`.)*

To install from a local clone in editable mode (for development):

```bash
git clone https://github.com/pratyanj/CLI-tool.git
cd CLI-tool
pip install -e ".[dev]"
```

### AI Agent Setup (Use Before Creating Files Manually)

Register the bundled `api-forger` skill for your AI coding agent (**Antigravity**, **Claude Code**, **Cursor**, or **OpenAI Codex**):

```bash
# Interactive arrow-key (↑/↓) or number selector
api-forger install-skill

# Or specify directly without prompts
api-forger install-skill --agent claude
api-forger install-skill --agent all
```

Agents can run non-interactive, machine-readable commands anywhere with `--yes --json`:

```bash
api-forger create-project my_project --type modular-monolith --apps users,orders --yes --json
```

---

## 📂 CLI Code Structure & Logic

The CLI codebase is organized into modular components inside `api_forge/`:

- **`api_forge/__init__.py` & `api_forge/sdk.py`**
  - **Python Library API:** Exposes `create_project()`, `add_features()`, `list_templates()`, `list_models()`, `GenerationResult`, `FeatureInjectionResult`, and `ProjectConfig` for programmatic usage.
- **`api_forge/cli.py`**
  - **CLI Entry Point:** Defines all Click commands (`create-project`, `add-feature`, `list-templates`, `list-models`, `list-plugins`, `install-skill`), `--yes` / `--json` agent flags, and generation orchestration.
- **`api_forge/skills/api-forger/SKILL.md`**
  - **Bundled Agent Skill:** Installed globally via `api-forger install-skill` so AI agents scaffold with `api-forger` automatically.
- **`api_forge/interactive.py`**
  - **Interactive Wizard:** Rich-powered 10-step guided prompt flow launched when running `create-project` with `--interactive` or without a project name.
- **`api_forge/config.py`**
  - **Configuration Model:** Defines `ProjectConfig`, architecture/template/auth/database enums (`ArchitectureType`, `TemplateStyle`, `AuthType`, `DatabaseType`), `SECRET_KEY` generation, and dependency resolution (`get_requirements()`).
- **`api_forge/validators.py`**
  - **Input Validation & Auto-Corrections:** Validates Python identifiers, reserved Python/Django/Windows names, service names, output directories, and config combinations (for example, auto-enabling Redis when `--celery` is selected).
- **`api_forge/generators/`**
  - **Core Scaffolding Engine:**
    - `base.py` (`BaseGenerator`): Orchestrates the 7-step generation pipeline (skeleton, split settings, URLs, WSGI/ASGI, apps, `.env`/`example.env`, `requirements.txt`, `.gitignore`, `README.md`, `Makefile`, and optional features).
    - `modular_monolith.py` (`ModularMonolithGenerator`): Domain-driven modular monolith generator with `shared/`, `infrastructure/`, `repositories/`, `tests/`, `scripts/`, and split `requirements/`.
    - `drf/`: Standard DRF generators (`simple.py`, `layered.py`, `feature_based.py`).
    - `microservices/`: Distributed architecture generators (`independent.py`, `monorepo.py`).
- **`api_forge/features/`**
  - **Post-Generation & Add-On Modules:**
    - `injector.py` (`ProjectDetector`, `FeatureInjector`): Powers `add-feature` to inspect and extend existing projects.
    - `model_templates.py`: Generates domain-ready apps (`user_profile`, `product`, `blog`, `order`, `notification`).
    - `deployment.py`: Generates Heroku, Railway, and Render deployment configs.
    - `makefile.py`: Generates a project `Makefile` with common dev, test, lint, Docker, and Celery commands.
- **`api_forge/plugins.py`**
  - **Plugin Manager:** Discovers and lazily loads third-party extensions registered via Python entry points.
- **`api_forge/utils/`**
  - **Utilities:** `console.py` (Rich banners, tables, file trees, quickstart panels), `file_ops.py` (`FileTracker`, file/directory creation, Jinja2 environment helpers), and `naming.py` (case conversion & name sanitization).
- **`api_forge/templates/`**
  - **Templates Directory:** Reserved directory for Jinja2 templates (currently generators produce starter files inline in Python, while `utils/file_ops.py` provides the Jinja2 loader).

---

## 🐍 Python Library Usage (`import api_forge`)

Use `api_forge` directly from Python scripts, tools, or agents without spawning a subprocess:

```python
from api_forge import add_features, create_project, list_models, list_templates

# Generate a Modular Monolith project in the current directory
result = create_project(
    "my_project",
    type="modular-monolith",
    apps=["users", "authentication", "customers", "orders", "payments"],
    auth="jwt",
    database="postgres",
    docker=True,
    output_dir=".",
)
print(result.project_dir, result.total_files)

# Inject features or model templates into an existing project
added = add_features("./my_project", features=["celery", "github-actions"], models=["product"])
print(added.changes)
```

---

## 💻 Commands & Usage

### 1. Create a New Project (`create-project`)

Run the interactive wizard or pass flags directly:

```bash
# Interactive Mode (guided 10-step wizard)
api-forger create-project --interactive

# Modular Monolith — Clean domain modules + shared/ + infrastructure/ + split requirements
api-forger create-project my_project --type modular-monolith --apps users,authentication,customers,orders,payments --auth jwt --database postgres --docker

# Standard DRF — Feature-Based with custom domain apps
api-forger create-project my_platform --type drf --template feature-based --apps users,products,orders --auth jwt --database postgres --docker

# Standard DRF — Layered Clean Architecture (default template)
api-forger create-project my_api --type drf --template layered --auth jwt --database postgres --celery --github-actions

# Microservices — Independent Services (one Django project per service)
api-forger create-project my_platform --type microservices --services users,orders,payments --database postgres --docker

# Microservices — Monorepo (single repo with shared package & Nginx config)
api-forger create-project my_platform --type microservices --services users,orders,payments --monorepo --auth jwt --docker
```

**Available Options:**

| Option | Values / Format | Default | Description |
| :--- | :--- | :--- | :--- |
| `--type` | `drf` \| `modular-monolith` \| `microservices` | `drf` | Target architecture style |
| `--template` | `simple` \| `layered` \| `feature-based` | `layered` | Internal app layout (for `--type drf`) |
| `--auth` | `none` \| `session` \| `jwt` | `none` | Authentication setup (`jwt` uses SimpleJWT) |
| `--database`, `--db` | `sqlite` \| `postgres` | `sqlite` | Database backend |
| `--apps` | Comma-separated names | `core` | Custom domain apps/modules for `drf` and `modular-monolith` |
| `--models` | Comma-separated templates | — | Inject pre-built domain apps (`user_profile,product,blog,order,notification`) |
| `--services` | Comma-separated names | — | Required for `--type microservices` (e.g. `users,orders,payments`) |
| `--monorepo` | Flag | `False` | Use monorepo layout for microservices |
| `--docker` | Flag | `False` | Generate `Dockerfile`(s) and `docker-compose.yml` |
| `--swagger` / `--no-swagger` | Flag | `True` | Include or disable `drf-spectacular` OpenAPI/Swagger UI |
| `--celery` | Flag | `False` | Add Celery background tasks (auto-enables `--redis`) |
| `--redis` | Flag | `False` | Configure Redis caching (`django-redis`) / Celery broker |
| `--github-actions` | Flag | `False` | Generate `.github/workflows/ci.yml` |
| `--deploy` | `none` \| `heroku` \| `railway` \| `render` | `none` | Generate cloud deployment configuration files |
| `--output-dir`, `-o` | Directory path | `.` | Destination directory |
| `--overwrite` | Flag | `False` | Replace target directory if it already exists |
| `--dry-run` | Flag | `False` | Preview generated paths without writing files |
| `--verbose`, `-v` | Flag | `False` | Print every file and directory created |
| `--interactive`, `-i` | Flag | `False` | Launch the interactive setup wizard |
| `--yes`, `-y` | Flag | `False` | Skip confirmation prompt (for scripts & agents) |
| `--json` | Flag | `False` | Output structured JSON (`list-templates`, `list-models`, `create-project`, `add-feature`) |

---

### 2. Inspect Templates & Built-in Models

```bash
# View all supported architecture templates
api-forger list-templates

# View pre-built domain model templates
api-forger list-models
```

Available `--models` templates:
- `user_profile` → scaffolds `apps/accounts/`
- `product` → scaffolds `apps/products/`
- `blog` → scaffolds `apps/blog/`
- `order` → scaffolds `apps/orders/`
- `notification` → scaffolds `apps/notifications/`

---

### 3. Add Features to an Existing Project (`add-feature`)

Incrementally inject integrations or model templates into an existing Django project (`manage.py` + `config/`):

```bash
# Add Docker, Celery, and Swagger to the current project
api-forger add-feature docker celery swagger

# Add deployment configs to a specific project directory
api-forger add-feature deploy-heroku --project-dir ./my_api

# Add Docker along with pre-built model templates (or --models alone)
api-forger add-feature docker --models user_profile,product
api-forger add-feature --models user_profile,product --json
```

**Supported `add-feature` targets:** `docker`, `celery`, `swagger`, `github-actions`, `redis`, `makefile`, `deploy-heroku`, `deploy-railway`, `deploy-render`.

---

### 4. Plugin Ecosystem (`list-plugins`)

API Forger supports third-party extensions registered via `setuptools` entry points:

- `api_forger.generators` — Custom architecture generators
- `api_forger.features` — Custom feature injectors
- `api_forger.model_templates` — Custom domain model templates

```bash
api-forger list-plugins
```

---

## 🏗️ Generated Project Structures

API Forger supports **Modular Monolith** (`--type modular-monolith`), **Standard DRF** (`--type drf`), and **Microservices** (`--type microservices`) project structures.

### 1. Modular Monolith (`--type modular-monolith`)

Designed for scalable domain-driven monoliths. Separates domain modules (`apps/` with `repositories/`), cross-cutting concerns (`shared/`), technical adapters (`infrastructure/`), project-level integration/e2e suites (`tests/`), startup scripts (`scripts/`), and environment-split dependencies (`requirements/`):

```text
my_project/
├── config/
│   ├── __init__.py                   # Loads Celery app when --celery is enabled
│   ├── settings/
│   │   ├── __init__.py               # Routes development (default), production, or test via DJANGO_ENV
│   │   ├── base.py                   # Shared DRF, RequestIDMiddleware, custom_exception_handler, DB, Redis, Celery
│   │   ├── development.py
│   │   ├── production.py
│   │   ├── test.py
│   │   └── heroku.py                 # (if --deploy heroku)
│   ├── urls.py                       # Mounts /api/v1/<module>/, Swagger, and JWT routes
│   ├── asgi.py
│   ├── wsgi.py
│   └── celery.py                     # (if --celery)
├── apps/
│   ├── __init__.py
│   └── users/                        # Defaults to core/; custom modules via --apps users,authentication,customers,orders,payments
│       ├── __init__.py
│       ├── apps.py
│       ├── admin.py
│       ├── permissions.py
│       ├── validators.py
│       ├── urls.py
│       ├── tasks.py                  # (if --celery)
│       ├── models/
│       │   ├── __init__.py
│       │   └── user.py               # Extends shared.utils.base_model.BaseModel
│       ├── serializers/
│       │   ├── __init__.py
│       │   └── user_serializer.py
│       ├── views/
│       │   ├── __init__.py
│       │   └── user_view.py          # Includes HealthCheckView
│       ├── services/
│       │   ├── __init__.py
│       │   └── user_service.py       # Write-side logic & domain event publishing
│       ├── selectors/
│       │   ├── __init__.py
│       │   └── user_selector.py      # Read-side queries exposed across modules
│       ├── repositories/
│       │   ├── __init__.py
│       │   └── user_repository.py    # Subclasses infrastructure.database.base.BaseRepository
│       └── tests/
│           ├── __init__.py
│           ├── test_models.py
│           ├── test_services.py
│           └── test_views.py
├── shared/
│   ├── __init__.py
│   ├── exceptions/                   # ApplicationError, NotFoundError, ConflictError, custom_exception_handler
│   ├── middleware/                   # RequestIDMiddleware (X-Request-ID)
│   ├── pagination/                   # StandardPagination
│   ├── permissions/                  # IsOwnerOrReadOnly, IsAdminOrReadOnly
│   ├── utils/                        # BaseModel, generate_unique_id()
│   └── constants/                    # DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE
├── infrastructure/
│   ├── __init__.py
│   ├── database/                     # BaseRepository
│   ├── cache/                        # CacheService
│   ├── messaging/                    # DomainEvent & in-process EventBus
│   ├── storage/                      # StorageBackend
│   └── external_apis/                # BaseAPIClient
├── tests/
│   ├── __init__.py
│   ├── integration/
│   │   ├── __init__.py
│   │   └── test_health.py
│   └── e2e/
│       ├── __init__.py
│       └── test_api_flow.py
├── scripts/
│   └── entrypoint.sh
├── requirements/
│   ├── base.txt
│   ├── development.txt
│   └── production.txt
├── .github/
│   └── workflows/
│       └── ci.yml                    # (if --github-actions)
├── manage.py
├── .env
├── .env.example
├── .gitignore
├── Makefile
├── Dockerfile                        # (if --docker; installs requirements/production.txt)
├── docker-compose.yml                # (if --docker)
├── .dockerignore                     # (if --docker)
└── README.md
```

### 2. Standard DRF (`--type drf`)

Single-project DRF layouts with `config/`, `apps/`, `requirements.txt`, `.env`, and `example.env`. Choose a template style via `--template`:

#### Option A: Feature-Based (`--template feature-based`)

Includes a shared `apps/common/` module alongside your domain apps (`--apps`):

```text
my_platform/
├── config/
│   ├── __init__.py                   # Loads Celery app when --celery is enabled
│   ├── asgi.py
│   ├── wsgi.py
│   ├── urls.py                       # Mounts /api/v1/<app>/, Swagger, and JWT routes
│   ├── celery.py                     # (if --celery)
│   └── settings/
│       ├── __init__.py               # Switches local/production via DJANGO_ENV
│       ├── base.py                   # Shared DRF, CORS, DB, Redis, Celery, Swagger config
│       ├── local.py
│       ├── production.py
│       └── heroku.py                 # (if --deploy heroku)
├── apps/
│   ├── __init__.py
│   ├── common/                       # Shared utilities across domain modules
│   │   ├── __init__.py
│   │   ├── apps.py
│   │   ├── base_model.py             # Abstract BaseModel (created_at, updated_at)
│   │   ├── exceptions.py             # ServiceUnavailable, ConflictError
│   │   ├── mixins.py                 # MultiSerializerMixin
│   │   ├── pagination.py             # StandardPagination
│   │   └── utils.py                  # generate_unique_id()
│   ├── users/                        # Domain module (from --apps; defaults to core/)
│   │   ├── __init__.py
│   │   ├── apps.py
│   │   ├── admin.py
│   │   ├── choices.py
│   │   ├── constants.py
│   │   ├── models.py
│   │   ├── permissions.py
│   │   ├── selectors.py              # Read/query layer
│   │   ├── serializers.py
│   │   ├── services.py               # Business/write logic layer
│   │   ├── tasks.py                  # (if --celery)
│   │   ├── tests.py
│   │   ├── urls.py
│   │   └── views.py
│   └── orders/                       # Additional domain module(s)
│       └── ...
├── .github/
│   └── workflows/
│       └── ci.yml                    # (if --github-actions)
├── .env                              # Local environment variables (gitignored)
├── example.env                       # Safe environment template
├── .gitignore
├── .dockerignore                     # (if --docker)
├── Dockerfile                        # (if --docker)
├── docker-compose.yml                # (if --docker)
├── Makefile                          # Dev automation (run, migrate, test, lint, docker)
├── manage.py
├── requirements.txt
└── README.md
```

#### Option B: Layered Clean Architecture (`--template layered`, default)

Best for teams wanting strict separation of concerns inside every domain app (`models/`, `views/`, `serializers/`, `services/`, `selectors/`, `tests/` as sub-packages):

```text
my_api/
├── config/
│   ├── __init__.py
│   ├── asgi.py
│   ├── wsgi.py
│   ├── urls.py
│   ├── celery.py                     # (if --celery)
│   └── settings/
│       ├── __init__.py
│       ├── base.py
│       ├── local.py
│       └── production.py
├── apps/
│   ├── __init__.py
│   └── core/                         # Or custom modules via --apps users,orders
│       ├── __init__.py
│       ├── apps.py
│       ├── admin.py
│       ├── choices.py
│       ├── constants.py
│       ├── permissions.py
│       ├── tasks.py                  # (if --celery)
│       ├── urls.py
│       ├── models/
│       │   ├── __init__.py
│       │   └── base.py               # Abstract BaseModel
│       ├── serializers/
│       │   └── __init__.py
│       ├── services/                 # Write operations & business rules
│       │   └── __init__.py
│       ├── selectors/                # Complex queries & read operations
│       │   └── __init__.py
│       ├── views/
│       │   ├── __init__.py
│       │   └── health.py             # GET /api/v1/<app>/health/
│       └── tests/
│           ├── __init__.py
│           └── test_health.py
├── Makefile
├── manage.py
├── requirements.txt
├── .env
├── example.env
├── .gitignore
└── README.md
```

#### Option C: Simple Flat Structure (`--template simple`)

Uses the same `config/` and root layout as above, but places flat files (`models.py`, `views.py`, `serializers.py`, `services.py`, `selectors.py`, `urls.py`, `admin.py`, `permissions.py`, `constants.py`, `choices.py`, `tests.py`) directly inside `apps/<app>/` without an `apps/common/` module.

> **Optional DRF files:**
> - `--models user_profile,product` adds pre-built domain apps (`apps/accounts/`, `apps/products/`, `apps/blog/`, `apps/orders/`, `apps/notifications/`).
> - `--deploy heroku` adds `Procfile`, `runtime.txt`, `app.json`, and `config/settings/heroku.py`.
> - `--deploy railway` adds `railway.toml`, `railway.json`, and `nixpacks.toml`.
> - `--deploy render` adds `render.yaml` and `build.sh`.

---

### 3. Microservices (`--type microservices --services users,orders,payments`)

Microservices mode splits each business capability into its own Django project under `services/`, assigned sequential default ports (`8000`, `8001`, `8002`, ...).

#### Option A: Independent Services (default, without `--monorepo`)

Each service is a completely self-contained Django project with its own `config/`, `apps/`, `manage.py`, `.env`, `requirements.txt`, and optional `Dockerfile` — ideal for independent repositories or independent deployments:

```text
my_platform/
├── services/
│   ├── users_service/                # Port 8000
│   │   ├── config/
│   │   │   ├── __init__.py
│   │   │   ├── asgi.py
│   │   │   ├── wsgi.py
│   │   │   ├── urls.py               # /admin/, /api/v1/users/, Swagger, JWT
│   │   │   ├── celery.py             # (if --celery)
│   │   │   └── settings/
│   │   │       ├── __init__.py
│   │   │       ├── base.py
│   │   │       ├── local.py
│   │   │       └── production.py
│   │   ├── apps/
│   │   │   ├── __init__.py
│   │   │   └── users/                # Service app (models, views, serializers, services, selectors, urls, tests)
│   │   ├── .env
│   │   ├── example.env
│   │   ├── .gitignore
│   │   ├── Dockerfile                # (if --docker)
│   │   ├── manage.py
│   │   ├── requirements.txt
│   │   └── README.md
│   ├── orders_service/               # Port 8001
│   │   └── ...
│   └── payments_service/             # Port 8002
│       └── ...
├── .github/
│   └── workflows/
│       └── ci.yml                    # (if --github-actions)
├── docker-compose.yml                # (if --docker; services, per-service Postgres DBs, Redis)
└── README.md                         # Platform overview & per-service run instructions
```

#### Option B: Monorepo Microservices (`--monorepo`)

Keeps all services in a single repository alongside a shared Python package (`shared/`), Nginx gateway config (`infra/`), and centralized Dockerfiles (`docker/`):

```text
my_platform/
├── services/
│   ├── users/                        # Port 8000
│   │   ├── config/
│   │   │   ├── __init__.py
│   │   │   ├── asgi.py
│   │   │   ├── wsgi.py
│   │   │   ├── urls.py               # /admin/, /api/v1/users/, Swagger
│   │   │   └── settings/
│   │   │       ├── __init__.py
│   │   │       ├── base.py
│   │   │       ├── local.py
│   │   │       └── production.py
│   │   ├── apps/
│   │   │   ├── __init__.py
│   │   │   └── users/                # Service app (models, views, serializers, services, selectors, urls, tests)
│   │   ├── .env
│   │   ├── manage.py                 # Injects monorepo root into sys.path for shared/ imports
│   │   └── requirements.txt
│   ├── orders/                       # Port 8001
│   │   └── ...
│   └── payments/                     # Port 8002
│       └── ...
├── shared/                           # Cross-service shared Python package
│   ├── __init__.py
│   ├── auth_helpers.py               # validate_service_token(), get_service_headers()
│   ├── base_model.py                 # Abstract BaseModel (created_at, updated_at)
│   ├── service_client.py             # HTTP ServiceClient for inter-service calls
│   └── utils.py                      # generate_uid(), hash_string()
├── infra/
│   └── nginx.conf                    # Reverse proxy routing /api/v1/<service>/ to each upstream
├── docker/                           # (if --docker)
│   ├── Dockerfile.users
│   ├── Dockerfile.orders
│   └── Dockerfile.payments
├── .github/
│   └── workflows/
│       └── ci.yml                    # (if --github-actions)
├── .gitignore
├── docker-compose.yml                # (if --docker)
├── setup.py                          # Installs <project>-shared package (`pip install -e .`)
└── README.md
```

---

## 🧪 Development & Testing

Install development dependencies (`pytest`, `pytest-cov`, `ruff`) and run the test suite:

```bash
pip install -e ".[dev]"
pytest
```

### Publishing to PyPI

This repository includes [`.github/workflows/publish.yml`](.github/workflows/publish.yml) configured for PyPI Trusted Publishing on version tags (`v*`) or GitHub Releases:

1. Bump `version` in `pyproject.toml`.
2. Configure a Trusted Publisher on PyPI (`api-forger`, repository `pratyanj/CLI-tool`, workflow `publish.yml`, environment `pypi`).
3. Push a version tag (`git tag v0.1.0 && git push origin v0.1.0`) or publish a GitHub Release, or upload manually via `uv build && uv publish`.
