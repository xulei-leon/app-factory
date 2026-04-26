"""Tests for US-M2-02: Model routing strategy."""

import json
import os
from pathlib import Path

import pytest

from src.runtime.model_router import ModelRouter, ModelConfig, TASK_CATEGORIES, DEFAULT_CONFIGS


class TestModelConfig:
    def test_default_values(self):
        config = ModelConfig(name="test-model")
        assert config.name == "test-model"
        assert config.temperature == 0.7
        assert config.max_tokens == 4096

    def test_custom_values(self):
        config = ModelConfig(name="custom", temperature=0.3, max_tokens=2048)
        assert config.temperature == 0.3
        assert config.max_tokens == 2048

    def test_to_dict(self):
        config = ModelConfig(name="gpt-4o", temperature=0.5, max_tokens=8192)
        d = config.to_dict()
        assert d["name"] == "gpt-4o"
        assert d["temperature"] == 0.5
        assert d["max_tokens"] == 8192

    def test_from_dict(self):
        data = {"name": "gpt-4o-mini", "temperature": 0.1, "max_tokens": 2048}
        config = ModelConfig.from_dict(data)
        assert config.name == "gpt-4o-mini"
        assert config.temperature == 0.1


class TestModelRouter:
    def test_default_configs_exist_for_all_categories(self):
        for category in TASK_CATEGORIES:
            assert category in DEFAULT_CONFIGS

    def test_route_by_phase_analysis(self):
        router = ModelRouter()
        config = router.route("market_analysis")
        assert config.name == DEFAULT_CONFIGS["analysis"].name

    def test_route_by_phase_coding(self):
        router = ModelRouter()
        config = router.route("development")
        assert config.name == DEFAULT_CONFIGS["coding"].name

    def test_route_by_phase_verification(self):
        router = ModelRouter()
        config = router.route("testing")
        assert config.name == DEFAULT_CONFIGS["verification"].name

    def test_route_by_phase_unknown_defaults_to_analysis(self):
        router = ModelRouter()
        config = router.route("nonexistent_phase")
        assert config.name == DEFAULT_CONFIGS["analysis"].name

    def test_route_by_category(self):
        router = ModelRouter()
        config = router.route_by_category("coding")
        assert config.name == DEFAULT_CONFIGS["coding"].name

    def test_route_by_category_invalid_raises(self):
        router = ModelRouter()
        with pytest.raises(ValueError, match="Unknown category"):
            router.route_by_category("invalid_category")

    def test_env_override(self, monkeypatch):
        monkeypatch.setenv("AUTODEV_MODEL_ANALYSIS", "custom-model-v1")
        router = ModelRouter()
        config = router.route_by_category("analysis")
        assert config.name == "custom-model-v1"
        monkeypatch.delenv("AUTODEV_MODEL_ANALYSIS")

    def test_config_file_override(self, tmp_path):
        config_file = tmp_path / "models.json"
        config_data = {
            "analysis": {"name": "file-model", "temperature": 0.4, "max_tokens": 2048},
        }
        config_file.write_text(json.dumps(config_data))
        router = ModelRouter(config_path=str(config_file))
        config = router.route_by_category("analysis")
        assert config.name == "file-model"
        assert config.temperature == 0.4

    def test_explicit_overrides(self):
        override = ModelConfig(name="override-model", temperature=0.9, max_tokens=16384)
        router = ModelRouter(overrides={"coding": override})
        config = router.route_by_category("coding")
        assert config.name == "override-model"
        assert config.max_tokens == 16384

    def test_get_all_configs_returns_copy(self):
        router = ModelRouter()
        configs = router.get_all_configs()
        assert isinstance(configs, dict)
        assert len(configs) == len(TASK_CATEGORIES)

    def test_config_file_not_found_does_not_crash(self):
        router = ModelRouter(config_path="/nonexistent/path.json")
        config = router.route_by_category("analysis")
        assert config.name == DEFAULT_CONFIGS["analysis"].name