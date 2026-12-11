"""
API Forger — Django REST Framework Project Generator Library & CLI.

Use as a Python library:
    from api_forge import create_project, add_features, list_templates, list_models

Or via CLI from any folder:
    api-forger create-project my_api --type modular-monolith --yes
"""

from api_forge.config import (
    ArchitectureType,
    AuthType,
    DatabaseType,
    ProjectConfig,
    TemplateStyle,
)
from api_forge.generators import get_generator
from api_forge.sdk import (
    FeatureInjectionResult,
    GenerationResult,
    add_features,
    create_project,
    list_models,
    list_templates,
)
from api_forge.validators import ValidationError

__version__ = "0.1.1"
__app_name__ = "api-forger"

__all__ = [
    "__version__",
    "__app_name__",
    "ArchitectureType",
    "AuthType",
    "DatabaseType",
    "FeatureInjectionResult",
    "GenerationResult",
    "ProjectConfig",
    "TemplateStyle",
    "ValidationError",
    "add_features",
    "create_project",
    "get_generator",
    "list_models",
    "list_templates",
]
