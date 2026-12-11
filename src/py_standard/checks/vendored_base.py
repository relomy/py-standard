"""The consumer's vendored Ruff base must match the bundled one byte-for-byte."""

from importlib import resources
from importlib.metadata import version
from pathlib import Path

from py_standard.config import Consumer

VENDORED_PATH = Path(".py-standard/ruff-base.toml")


def _bundled() -> bytes:
    return resources.files("py_standard").joinpath("data/ruff-base.toml").read_bytes()


def run(consumer: Consumer) -> list[str]:
    vendored = consumer.path / VENDORED_PATH
    if not vendored.is_file():
        return [f"{VENDORED_PATH} is missing: vendor the Ruff base from this tag"]
    actual = vendored.read_bytes()
    if actual == _bundled():
        return []
    return [
        f"{VENDORED_PATH} differs from the base bundled with py-standard "
        f"v{version('py-standard')}; revert local edits or re-vendor from the pinned tag"
    ]
