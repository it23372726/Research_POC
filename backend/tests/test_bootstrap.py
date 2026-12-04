"""Minimal checks for the dependency-free bootstrap."""

import sys
import tomllib
import unittest
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND / "src"))

import research_poc


class BootstrapTests(unittest.TestCase):
    def test_project_version_matches_package(self):
        with (BACKEND / "pyproject.toml").open("rb") as source:
            config = tomllib.load(source)
        self.assertEqual(config["project"]["version"], research_poc.__version__)

    def test_python_pin_matches_project_policy(self):
        pin = (BACKEND.parent / ".python-version").read_text().strip()
        self.assertEqual(pin, "3.12.16")
        with (BACKEND / "pyproject.toml").open("rb") as source:
            config = tomllib.load(source)
        self.assertEqual(config["project"]["requires-python"], ">=3.12,<3.13")


if __name__ == "__main__":
    unittest.main()
