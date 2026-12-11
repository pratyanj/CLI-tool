"""
Generator package.

Provides the factory function `get_generator()` that returns the
correct generator class based on the project configuration.
"""

from __future__ import annotations

from api_forge.config import ArchitectureType, ProjectConfig, TemplateStyle
from api_forge.generators.base import BaseGenerator


def get_generator(config: ProjectConfig) -> BaseGenerator:
    """
    Factory function: returns the appropriate generator based on config.

    Raises:
        ValueError: If the architecture type or template style is not supported.
    """
    if config.type == ArchitectureType.DRF:
        match config.template:
            case TemplateStyle.SIMPLE:
                from api_forge.generators.drf.simple import SimpleDRFGenerator
                return SimpleDRFGenerator(config)
            case TemplateStyle.LAYERED:
                from api_forge.generators.drf.layered import LayeredDRFGenerator
                return LayeredDRFGenerator(config)
            case TemplateStyle.FEATURE_BASED:
                from api_forge.generators.drf.feature_based import FeatureBasedDRFGenerator
                return FeatureBasedDRFGenerator(config)
            case _:
                raise ValueError(f"Unsupported DRF template style: {config.template}")

    elif config.type == ArchitectureType.MODULAR_MONOLITH:
        from api_forge.generators.modular_monolith import ModularMonolithGenerator
        return ModularMonolithGenerator(config)

    elif config.type == ArchitectureType.MICROSERVICES:
        if config.monorepo:
            from api_forge.generators.microservices.monorepo import MonorepoGenerator
            return MonorepoGenerator(config)
        else:
            from api_forge.generators.microservices.independent import IndependentServicesGenerator
            return IndependentServicesGenerator(config)

    else:
        raise ValueError(f"Unsupported architecture type: {config.type}")
