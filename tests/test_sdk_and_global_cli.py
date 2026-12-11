"""Tests for the Python library SDK, --yes/--json agent CLI flags, and install-skill."""

import json

import pytest
from click.testing import CliRunner

import api_forge
from api_forge import ValidationError, add_features, create_project, list_models, list_templates
from api_forge.cli import cli


class TestPythonLibrarySDK:
    """Test programmatic Python library usage."""

    def test_create_project_and_add_features_quietly(self, tmp_path, capsys):
        res = create_project(
            "sdk_shop",
            type="modular-monolith",
            apps=["users", "orders"],
            auth="jwt",
            output_dir=tmp_path,
        )
        captured = capsys.readouterr()
        assert captured.out == ""
        assert res.project_name == "sdk_shop"
        assert res.architecture == "modular-monolith"
        assert res.total_files > 0
        assert (res.project_dir / "apps" / "users" / "repositories" / "user_repository.py").is_file()
        assert res.to_dict()["status"] == "ok"

        added = add_features(res.project_dir, features=["docker"], models=["product"])
        assert added.applied == 2
        assert (res.project_dir / "Dockerfile").is_file()
        assert (res.project_dir / "apps" / "products" / "models.py").is_file()

    def test_create_project_validation_error(self, tmp_path):
        with pytest.raises(ValidationError):
            create_project("platform", type="microservices", services=[], output_dir=tmp_path)

    def test_add_features_invalid_dir_raises(self, tmp_path):
        with pytest.raises(ValidationError):
            add_features(tmp_path, features=["docker"])

    def test_catalog_helpers(self):
        templates = list_templates()
        assert any(t["type"] == "modular-monolith" for t in templates)
        models = list_models()
        assert "product" in models
        assert hasattr(api_forge, "__version__")


class TestAgentFriendlyCLI:
    """Test --yes, --json, and install-skill commands."""

    def test_create_project_yes_json(self, tmp_path):
        runner = CliRunner()
        res = runner.invoke(cli, [
            "create-project", "agent_proj",
            "--type", "modular-monolith",
            "--apps", "users",
            "--output-dir", str(tmp_path),
            "--yes",
            "--json",
        ])
        assert res.exit_code == 0, res.output
        data = json.loads(res.output)
        assert data["status"] == "ok"
        assert data["project_name"] == "agent_proj"
        assert (tmp_path / "agent_proj" / "manage.py").is_file()

    def test_list_commands_json(self):
        runner = CliRunner()
        t_res = runner.invoke(cli, ["list-templates", "--json"])
        assert t_res.exit_code == 0
        assert any(t["type"] == "modular-monolith" for t in json.loads(t_res.output))

        m_res = runner.invoke(cli, ["list-models", "--json"])
        assert m_res.exit_code == 0
        assert "user_profile" in json.loads(m_res.output)

    def test_add_feature_models_only_json(self, tmp_path):
        proj = create_project("feat_proj", type="drf", output_dir=tmp_path).project_dir
        runner = CliRunner()
        res = runner.invoke(cli, [
            "add-feature",
            "--project-dir", str(proj),
            "--models", "blog",
            "--json",
        ])
        assert res.exit_code == 0, res.output
        data = json.loads(res.output)
        assert data["status"] == "ok"
        assert data["applied"] == 1
        assert (proj / "apps" / "blog" / "models.py").is_file()

    def test_install_skill_to_custom_target(self, tmp_path):
        runner = CliRunner()
        res = runner.invoke(cli, ["install-skill", "--target", str(tmp_path)])
        assert res.exit_code == 0, res.output
        installed = tmp_path / "api-forger" / "SKILL.md"
        assert installed.is_file()
        assert "api-forger" in installed.read_text(encoding="utf-8")

    def test_install_skill_agent_and_interactive_selection(self, tmp_path, monkeypatch):
        from api_forge import cli as cli_mod

        fake_paths = {
            "antigravity": ("Antigravity", tmp_path / "antigravity"),
            "claude": ("Claude Code", tmp_path / "claude"),
            "cursor": ("Cursor", tmp_path / "cursor"),
            "codex": ("OpenAI Codex", tmp_path / "codex"),
        }
        monkeypatch.setattr(cli_mod, "SKILL_AGENT_PATHS", fake_paths)

        runner = CliRunner()
        res_claude = runner.invoke(cli, ["install-skill", "--agent", "claude"])
        assert res_claude.exit_code == 0, res_claude.output
        assert (tmp_path / "claude" / "api-forger" / "SKILL.md").is_file()

        res_prompt = runner.invoke(cli, ["install-skill"], input="3\n")
        assert res_prompt.exit_code == 0, res_prompt.output
        assert (tmp_path / "cursor" / "api-forger" / "SKILL.md").is_file()

        res_all = runner.invoke(cli, ["install-skill", "--agent", "all"])
        assert res_all.exit_code == 0, res_all.output
        for _, root in fake_paths.values():
            assert (root / "api-forger" / "SKILL.md").is_file()
