"""
Tests for naming utilities.
"""

from api_forge.utils.naming import (
    to_snake_case,
    to_pascal_case,
    to_camel_case,
    to_title_case,
    sanitize_name,
    to_app_label,
    to_class_name,
    pluralize,
    singularize,
)


class TestToSnakeCase:
    def test_pascal_case(self):
        assert to_snake_case("MyProject") == "my_project"

    def test_camel_case(self):
        assert to_snake_case("myProject") == "my_project"

    def test_hyphenated(self):
        assert to_snake_case("my-project") == "my_project"

    def test_spaced(self):
        assert to_snake_case("My Project") == "my_project"

    def test_acronym(self):
        assert to_snake_case("MyAPIClient") == "my_api_client"

    def test_already_snake(self):
        assert to_snake_case("my_project") == "my_project"


class TestToPascalCase:
    def test_snake_case(self):
        assert to_pascal_case("my_project") == "MyProject"

    def test_hyphenated(self):
        assert to_pascal_case("my-project") == "MyProject"

    def test_spaced(self):
        assert to_pascal_case("my project") == "MyProject"

    def test_single_word(self):
        assert to_pascal_case("shop") == "Shop"


class TestToCamelCase:
    def test_snake_case(self):
        assert to_camel_case("my_project") == "myProject"

    def test_empty(self):
        assert to_camel_case("") == ""


class TestToTitleCase:
    def test_snake_case(self):
        assert to_title_case("my_project") == "My Project"

    def test_hyphenated(self):
        assert to_title_case("my-project") == "My Project"


class TestSanitizeName:
    def test_spaces(self):
        assert sanitize_name("My Project") == "my_project"

    def test_special_chars(self):
        assert sanitize_name("my-project!") == "my_project"

    def test_digit_start(self):
        assert sanitize_name("123app") == "_123app"

    def test_empty_returns_default(self):
        assert sanitize_name("!!!") == "project"

    def test_unicode(self):
        assert sanitize_name("café-api") == "cafe_api"


class TestPluralize:
    def test_regular(self):
        assert pluralize("user") == "users"

    def test_ending_s(self):
        assert pluralize("status") == "statuses"

    def test_ending_y(self):
        assert pluralize("category") == "categories"

    def test_ending_ay(self):
        assert pluralize("day") == "days"


class TestSingularize:
    def test_regular(self):
        assert singularize("users") == "user"
        assert singularize("orders") == "order"

    def test_ies(self):
        assert singularize("categories") == "category"

    def test_es_endings(self):
        assert singularize("addresses") == "address"
        assert singularize("statuses") == "status"

    def test_non_plural(self):
        assert singularize("authentication") == "authentication"
        assert singularize("core") == "core"
