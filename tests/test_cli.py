"""
Tests for the CLI interface.
"""

from click.testing import CliRunner
from api_forge.cli import cli


class TestCLIHelp:
    """Test CLI help and version commands."""

    def test_main_help(self):
        runner = CliRunner()
        result = runner.invoke(cli, ["--help"])
        assert result.exit_code == 0
        assert "API Forger" in result.output

    def test_version(self):
        from api_forge import __version__

        runner = CliRunner()
        result = runner.invoke(cli, ["--version"])
        assert result.exit_code == 0
        assert __version__ in result.output

    def test_create_project_help(self):
        runner = CliRunner()
        result = runner.invoke(cli, ["create-project", "--help"])
        assert result.exit_code == 0
        assert "--type" in result.output
        assert "--auth" in result.output
        assert "--template" in result.output

    def test_list_templates(self):
        runner = CliRunner()
        result = runner.invoke(cli, ["list-templates"])
        assert result.exit_code == 0
        assert "simple" in result.output
        assert "layered" in result.output


class TestCreateProject:
    """Test the create-project command."""

    def test_dry_run(self, tmp_path):
        runner = CliRunner()
        result = runner.invoke(cli, [
            "create-project", "test_project",
            "--type", "drf",
            "--template", "simple",
            "--output-dir", str(tmp_path),
            "--dry-run",
        ])
        assert result.exit_code == 0

    def test_invalid_project_name(self, tmp_path):
        runner = CliRunner()
        result = runner.invoke(cli, [
            "create-project", "import",
            "--output-dir", str(tmp_path),
            "--dry-run",
        ])
        # Should fail validation (import is a keyword)
        assert result.exit_code == 1
