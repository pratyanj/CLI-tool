"""
Plugin system for API Forger.

Allows community extensions via entry points. Third-party packages
can register:
  - Custom generators (new architecture types or template styles)
  - Custom feature injectors (new features for add-feature)
  - Custom model templates (new domain models)

Plugin authors register via setuptools entry_points in their pyproject.toml:

    [project.entry-points."api_forger.generators"]
    graphql = "my_plugin.generators:GraphQLGenerator"

    [project.entry-points."api_forger.features"]
    graphql = "my_plugin.features:GraphQLFeatureInjector"

    [project.entry-points."api_forger.model_templates"]
    ecommerce = "my_plugin.models:EcommerceTemplates"
"""

from __future__ import annotations

import importlib.metadata
from dataclasses import dataclass, field
from typing import Any

from api_forge.utils.console import print_info, print_warning


# ── Plugin Entry Point Groups ────────────────────────────────────

EP_GENERATORS = "api_forger.generators"
EP_FEATURES = "api_forger.features"
EP_MODEL_TEMPLATES = "api_forger.model_templates"


# ── Plugin Info ──────────────────────────────────────────────────


@dataclass
class PluginInfo:
    """Metadata about a discovered plugin."""
    name: str
    group: str
    entry_point: str
    module: str
    loaded: bool = False
    error: str | None = None
    instance: Any = None


# ── Plugin Manager ───────────────────────────────────────────────


class PluginManager:
    """
    Discover and manage API Forger plugins.

    Scans entry points registered by installed packages and loads
    them on demand. Plugins are lazily loaded — only instantiated
    when actually needed.
    """

    def __init__(self):
        self._plugins: dict[str, list[PluginInfo]] = {
            EP_GENERATORS: [],
            EP_FEATURES: [],
            EP_MODEL_TEMPLATES: [],
        }
        self._discovered = False

    def discover(self) -> None:
        """Scan all installed packages for API Forger plugins."""
        if self._discovered:
            return

        for group in self._plugins:
            try:
                eps = importlib.metadata.entry_points()
                # Python 3.12+ returns a SelectableGroups dict-like
                if hasattr(eps, "select"):
                    group_eps = eps.select(group=group)
                else:
                    group_eps = eps.get(group, [])

                for ep in group_eps:
                    info = PluginInfo(
                        name=ep.name,
                        group=group,
                        entry_point=str(ep),
                        module=ep.value if hasattr(ep, "value") else str(ep),
                    )
                    self._plugins[group].append(info)

            except Exception as e:
                print_warning(f"Error discovering plugins for {group}: {e}")

        self._discovered = True

    def get_generators(self) -> list[PluginInfo]:
        """Return all discovered generator plugins."""
        self.discover()
        return self._plugins[EP_GENERATORS]

    def get_features(self) -> list[PluginInfo]:
        """Return all discovered feature plugins."""
        self.discover()
        return self._plugins[EP_FEATURES]

    def get_model_templates(self) -> list[PluginInfo]:
        """Return all discovered model template plugins."""
        self.discover()
        return self._plugins[EP_MODEL_TEMPLATES]

    def load_plugin(self, info: PluginInfo) -> Any | None:
        """
        Lazily load a plugin and return its class/factory.

        Returns None if loading fails.
        """
        if info.loaded:
            return info.instance

        try:
            # Parse "module.path:ClassName" format
            ep = importlib.metadata.EntryPoint(
                name=info.name,
                value=info.module,
                group=info.group,
            )
            info.instance = ep.load()
            info.loaded = True
            return info.instance

        except Exception as e:
            info.error = str(e)
            info.loaded = True
            print_warning(f"Failed to load plugin '{info.name}': {e}")
            return None

    def get_all_discovered(self) -> list[PluginInfo]:
        """Return all discovered plugins across all groups."""
        self.discover()
        all_plugins = []
        for group_plugins in self._plugins.values():
            all_plugins.extend(group_plugins)
        return all_plugins

    @property
    def has_plugins(self) -> bool:
        """Check if any plugins are installed."""
        self.discover()
        return any(len(plugins) > 0 for plugins in self._plugins.values())

    def summary(self) -> dict[str, int]:
        """Return a count of plugins by group."""
        self.discover()
        return {
            group: len(plugins)
            for group, plugins in self._plugins.items()
        }


# ── Global Instance ──────────────────────────────────────────────

_manager: PluginManager | None = None


def get_plugin_manager() -> PluginManager:
    """Return the global plugin manager singleton."""
    global _manager
    if _manager is None:
        _manager = PluginManager()
    return _manager
