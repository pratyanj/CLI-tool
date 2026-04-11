"""
Simple DRF Generator (Option A).

Generates a flat app-based project structure where each app
contains its files directly (models.py, views.py, etc.)
without nested subdirectories.

Best for: small projects, MVPs, quick prototyping.
"""

from __future__ import annotations

from api_forge.generators.base import BaseGenerator


class SimpleDRFGenerator(BaseGenerator):
    """Generator for the simple (flat) DRF project template."""

    def get_app_names(self) -> list[str]:
        """Return default apps for this template."""
        return self.config.default_apps

    def create_apps(self) -> None:
        """Create apps with flat file structure."""
        apps_dir = self.project_root / "apps"

        for app_name in self.get_app_names():
            app_dir = apps_dir / app_name
            self._create_simple_app(app_dir, app_name)
