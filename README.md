# API Forger 🛠️

API Forger is a powerful Python CLI tool that generates complete, production-ready Django REST Framework project structures in a single command. 

Tired of manually setting up `django-admin startproject` and configuring DRF, users, services, PostgreSQL, Docker, Swagger, and Celery over and over again? **API Forger** automates the entire process, creating a clean boilerplate aligned with industry standards for both monolithic REST APIs and Microservices.

## 🚀 Getting Started

### Installation

For developers cloning this repository, you can install the CLI tool locally in development mode:

```bash
# 1. Clone the repository
git clone https://github.com/pratyanj/api-forger.git
cd api-forger

# 2. Create a virtual environment (optional but recommended)
python -m venv .venv

# On Windows:
.venv\Scripts\activate
# On macOS/Linux:
source .venv/bin/activate

# 3. Install the package in editable mode
pip install -e .
```

You can now use the `api-forger` command anywhere!

## 📂 Code Structure & Logic

Understanding the codebase is simple. The core logic is split into intuitive modules:

- **`api_forge/cli.py`** 
  - **The Entry Point:** This is where the CLI commands (`create-project`, `add-feature`, `list-templates`, etc.) and arguments are defined using the `Click` library. It acts as the router for the application.
- **`api_forge/config.py`** & **`api_forge/validators.py`**
  - **Configuration:** Defines settings dataclasses (`ProjectConfig`) and validates the logic of user inputs to ensure impossible combinations don't crash generation.
- **`api_forge/generators/`** 
  - **The Core Engine:** Contains the logic to create the project. 
  - `base.py` provides foundational scaffolding strategies.
  - `drf/` handles standard monolithic Django Rest Framework templates.
  - `microservices/` handles independent services and monorepo architectures.
- **`api_forge/features/`** 
  - **Modules & Injections:** Logic for injecting specific tools (like Docker, Celery, Swagger, Deployments) either during initialization or after project generation via the `add-feature` command.
- **`api_forge/templates/`** 
  - **Jinja2 Templates:** This folder holds all the starter code templates (`.j2` or `.jinja2`). When generators run, they fill in these templates with project-specific variables to produce actual Python files.

## 💻 Commands & Usage

API Forger provides several commands to create and enhance projects.

### 1. Create a New Project

You can run the interactive wizard or pass arguments directly:

```bash
# Interactive Mode (Ask Questions)
api-forger create-project --interactive

# Create a standard DRF project
api-forger create-project my_api --type drf --template layered --auth jwt --database postgres --swagger

# Create a microservices architecture
api-forger create-project my_platform --type microservices --services users,orders,payments --monorepo
```

**Common Flags:**
- `--type [drf|microservices]`: Choose your architecture.
- `--template [simple|layered|feature-based]`: The internal structure style.
- `--auth [none|session|jwt]`: Connect authentication.
- `--database [sqlite|postgres]`: Choose your database.
- `--docker`, `--celery`, `--redis`, `--github-actions`: Add specific integrations.

### 2. Available Templates & Models

Explore the pre-built options you can integrate:

```bash
# See the differences between project architectures
api-forger list-templates

# View all pre-built models you can inject
api-forger list-models
```

### 3. Add Features to an Existing Project

Already started? You can add features sequentially using `add-feature`:

```bash
# Add Docker and Celery to the current project directory
api-forger add-feature docker celery swagger

# Inject pre-built model templates
api-forger add-feature --models user_profile,product
```

### 4. Plugin Ecosystem

API Forger supports community plugins for custom generators, features, and model templates.
```bash
# Check installed plugins
api-forger list-plugins
```

## 🏗️ Generated Architecture Strategies

API Forger supports two core approaches:

1. **Standard DRF (`--type drf`)**
   Ideal for single-server APIs. Features split architectures like `simple` (flat Django apps), `layered` (clean architecture with separation of services/selectors/views), and `feature-based` (vertical slicing).
2. **Microservices (`--type microservices`)**
   Ideal for distributed team scaling. Sets up independent Django applications per service or packages them elegantly into a monorepo setup for shared infrastructure.
