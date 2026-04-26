"""Model routing strategy — selects model configuration by task category."""

from __future__ import annotations

import json
import logging
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


@dataclass
class ModelConfig:
    """Configuration for a single model endpoint."""
    name: str
    temperature: float = 0.7
    max_tokens: int = 4096

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ModelConfig:
        return cls(
            name=data["name"],
            temperature=data.get("temperature", 0.7),
            max_tokens=data.get("max_tokens", 4096),
        )


TASK_CATEGORIES = ["analysis", "coding", "verification", "batch"]

DEFAULT_CONFIGS: dict[str, ModelConfig] = {
    "analysis": ModelConfig(name="gpt-4o", temperature=0.3, max_tokens=8192),
    "coding": ModelConfig(name="gpt-4o", temperature=0.2, max_tokens=8192),
    "verification": ModelConfig(name="gpt-4o-mini", temperature=0.1, max_tokens=4096),
    "batch": ModelConfig(name="gpt-4o-mini", temperature=0.5, max_tokens=4096),
}

PHASE_TO_CATEGORY: dict[str, str] = {
    "market_analysis": "analysis",
    "product_spec": "analysis",
    "development": "coding",
    "testing": "verification",
    "release_approval": "verification",
    "project_approval": "verification",
}


class ModelRouter:
    """Routes tasks to appropriate model configurations based on task category.

    Supports overriding defaults via environment variables or a config file.
    Environment variable format: AUTODEV_MODEL_<CATEGORY>=model_name
    Config file format: JSON with category -> {name, temperature, max_tokens}
    """

    def __init__(
        self,
        config_path: str | Path | None = None,
        overrides: dict[str, ModelConfig] | None = None,
    ) -> None:
        """Initialize with optional config file path and explicit overrides.

        Args:
            config_path: Path to JSON config file with model configurations.
            overrides: Explicit model config overrides by task category.
        """
        self._configs: dict[str, ModelConfig] = dict(DEFAULT_CONFIGS)
        self._apply_env_overrides()
        if config_path:
            self._apply_config_file(config_path)
        if overrides:
            for category, config in overrides.items():
                self._configs[category] = config

    def route(self, phase: str) -> ModelConfig:
        """Select model configuration for a given phase.

        Args:
            phase: The workflow phase name.

        Returns:
            ModelConfig for the appropriate model.
        """
        category = PHASE_TO_CATEGORY.get(phase, "analysis")
        config = self._configs.get(category, DEFAULT_CONFIGS["analysis"])
        logger.info(f"Routing phase '{phase}' to category '{category}' -> model '{config.name}'")
        return config

    def route_by_category(self, category: str) -> ModelConfig:
        """Select model configuration for a given task category.

        Args:
            category: One of analysis, coding, verification, batch.

        Returns:
            ModelConfig for the appropriate model.

        Raises:
            ValueError: If category is not recognized.
        """
        if category not in TASK_CATEGORIES:
            raise ValueError(
                f"Unknown category '{category}'. Must be one of: {TASK_CATEGORIES}"
            )
        config = self._configs.get(category, DEFAULT_CONFIGS[category])
        logger.info(f"Routing category '{category}' -> model '{config.name}'")
        return config

    def get_all_configs(self) -> dict[str, ModelConfig]:
        """Return a copy of all current model configurations."""
        return dict(self._configs)

    def _apply_env_overrides(self) -> None:
        """Override model configs from AUTODEV_MODEL_<CATEGORY> env vars."""
        for category in TASK_CATEGORIES:
            env_key = f"AUTODEV_MODEL_{category.upper()}"
            model_name = os.environ.get(env_key)
            if model_name:
                self._configs[category] = ModelConfig(name=model_name)
                logger.info(f"Environment override for '{category}': {model_name}")

    def _apply_config_file(self, config_path: str | Path) -> None:
        """Override model configs from a JSON config file.

        Args:
            config_path: Path to JSON file with model configuration.

        Raises:
            FileNotFoundError: If config file does not exist.
            json.JSONDecodeError: If config file is not valid JSON.
        """
        path = Path(config_path)
        if not path.is_file():
            logger.warning(f"Config file not found: {path}")
            return
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        for category, config_data in data.items():
            if category in TASK_CATEGORIES:
                self._configs[category] = ModelConfig.from_dict(config_data)
                logger.info(f"Config file override for '{category}': {config_data}")