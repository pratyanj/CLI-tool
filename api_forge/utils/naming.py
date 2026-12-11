"""
Name conversion and sanitization utilities.

Handles conversion between naming styles (snake_case, PascalCase, etc.)
and sanitizes user input into valid Python identifiers.
"""

from __future__ import annotations

import re
import unicodedata


def to_snake_case(name: str) -> str:
    """
    Convert a string to snake_case.

    Examples:
        'MyProject'   -> 'my_project'
        'my-project'  -> 'my_project'
        'My Project'  -> 'my_project'
        'myProject'   -> 'my_project'
        'MyAPIClient' -> 'my_api_client'
    """
    # Replace hyphens and spaces with underscores
    name = re.sub(r"[-\s]+", "_", name)

    # Insert underscore before uppercase letters that follow lowercase letters or digits
    name = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", name)

    # Insert underscore between consecutive uppercase letters followed by lowercase
    name = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1_\2", name)

    return name.lower().strip("_")


def to_pascal_case(name: str) -> str:
    """
    Convert a string to PascalCase.

    Examples:
        'my_project'  -> 'MyProject'
        'my-project'  -> 'MyProject'
        'my project'  -> 'MyProject'
        'my_api_tool' -> 'MyApiTool'
    """
    # Split on underscores, hyphens, and spaces
    parts = re.split(r"[-_\s]+", name)
    return "".join(part.capitalize() for part in parts if part)


def to_camel_case(name: str) -> str:
    """
    Convert a string to camelCase.

    Examples:
        'my_project'  -> 'myProject'
        'my-project'  -> 'myProject'
    """
    pascal = to_pascal_case(name)
    if not pascal:
        return ""
    return pascal[0].lower() + pascal[1:]


def to_title_case(name: str) -> str:
    """
    Convert a snake_case or hyphenated string to Title Case.

    Examples:
        'my_project'  -> 'My Project'
        'my-project'  -> 'My Project'
        'users_service' -> 'Users Service'
    """
    parts = re.split(r"[-_\s]+", name)
    return " ".join(part.capitalize() for part in parts if part)


def sanitize_name(name: str) -> str:
    """
    Sanitize a user-provided name into a valid Python identifier.

    Steps:
    1. Normalize unicode characters
    2. Replace hyphens and spaces with underscores
    3. Remove any character that's not alphanumeric or underscore
    4. Convert to lowercase & strip underscores
    5. Ensure it doesn't start with a digit

    Examples:
        'My Project!'  -> 'my_project'
        '123-app'      -> '_123_app'
        'hello world'  -> 'hello_world'
        'café-api'     -> 'cafe_api'
    """
    # Normalize unicode (e.g., é -> e)
    name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode("ascii")

    # Replace hyphens and spaces with underscores
    name = re.sub(r"[-\s]+", "_", name)

    # Remove any character that's not alphanumeric or underscore
    name = re.sub(r"[^a-zA-Z0-9_]", "", name)

    # Lowercase first
    name = name.lower()

    # Strip leading/trailing underscores
    name = name.strip("_")

    # If starts with a digit, prepend underscore (after stripping)
    if name and name[0].isdigit():
        name = f"_{name}"

    return name if name else "project"


def to_app_label(name: str) -> str:
    """
    Convert a name to a valid Django app label.

    Django app labels must be valid Python identifiers and should
    be short, lowercase, and contain no special characters.

    Examples:
        'users_service' -> 'users_service'
        'UserAuth'      -> 'user_auth'
    """
    return to_snake_case(sanitize_name(name))


def to_class_name(name: str) -> str:
    """
    Convert any name to a valid Python class name (PascalCase).

    Examples:
        'users_service' -> 'UsersService'
        'my-api'        -> 'MyApi'
    """
    return to_pascal_case(sanitize_name(name))


def pluralize(name: str) -> str:
    """
    Simple English pluralization.
    Not meant to be comprehensive — just handles common cases.

    Examples:
        'user'     -> 'users'
        'category' -> 'categories'
        'status'   -> 'statuses'
        'bus'      -> 'buses'
    """
    if not name:
        return name

    if name.endswith(("s", "x", "z", "sh", "ch")):
        return f"{name}es"
    if name.endswith("y") and len(name) > 1 and name[-2] not in "aeiou":
        return f"{name[:-1]}ies"
    return f"{name}s"


def singularize(name: str) -> str:
    """
    Simple English singularization for module file naming.

    Examples:
        'users'          -> 'user'
        'categories'     -> 'category'
        'addresses'      -> 'address'
        'authentication' -> 'authentication'
    """
    if not name or len(name) <= 2:
        return name

    if name.endswith("ies") and len(name) > 4:
        return f"{name[:-3]}y"
    if name.endswith(("ses", "xes", "zes", "shes", "ches")) and len(name) > 4:
        return name[:-2]
    if name.endswith("s") and not name.endswith(("ss", "us", "is")):
        return name[:-1]
    return name
