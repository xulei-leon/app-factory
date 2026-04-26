"""Tests for US-M1-01: Project scaffold initialization."""

import os
import subprocess
from pathlib import Path

import pytest

ROOT_DIR = Path(__file__).resolve().parent.parent

SRC_SUBPACKAGES = [
    "domain",
    "cli",
    "workflow",
    "workflow/phases",
    "runtime",
    "storage",
    "tools",
]


class TestProjectScaffold:
    def test_src_directory_exists(self):
        assert (ROOT_DIR / "src").is_dir()

    def test_src_subpackages_exist(self):
        for sub in SRC_SUBPACKAGES:
            pkg_dir = ROOT_DIR / "src" / sub
            assert pkg_dir.is_dir(), f"Missing src/{sub}/"

    def test_all_packages_have_init_py(self):
        for sub in SRC_SUBPACKAGES:
            init_file = ROOT_DIR / "src" / sub / "__init__.py"
            assert init_file.is_file(), f"Missing __init__.py in src/{sub}/"

    def test_pyproject_toml_exists(self):
        assert (ROOT_DIR / "pyproject.toml").is_file()

    def test_pyproject_toml_declares_python_version(self):
        content = (ROOT_DIR / "pyproject.toml").read_text()
        assert "requires-python" in content
        assert "3.11" in content

    def test_pyproject_toml_declares_core_dependencies(self):
        content = (ROOT_DIR / "pyproject.toml").read_text()
        assert "langgraph" in content
        assert "langchain-core" in content

    def test_pytest_runs_with_zero_failures(self):
        result = subprocess.run(
            ["python3", "-m", "pytest", "tests/", "--co", "-q"],
            cwd=str(ROOT_DIR),
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0

    def test_tests_directory_mirrors_src(self):
        for sub in SRC_SUBPACKAGES:
            test_dir = ROOT_DIR / "tests" / sub
            assert test_dir.is_dir(), f"Missing tests/{sub}/"
            assert (test_dir / "__init__.py").is_file(), f"Missing __init__.py in tests/{sub}/"