"""Shared config loading: one place that reads a consumer's TOML files.

A ``Consumer`` parses each file at most once. A missing or malformed file never
raises; it is recorded once in ``problems`` and reads as an empty table, so every
check sees the same thing and the run reports each file problem a single time.
"""

import re
import tomllib
from importlib import resources
from pathlib import Path

RUFF_TOML_NAMES = frozenset({"ruff.toml", ".ruff.toml"})
SKIPPED_DIRS = frozenset({".git", ".venv", "venv", "node_modules", "__pycache__"})


def ruff_base() -> dict:
    """The bundled Ruff base: the single source for the rule list and complexity cap."""
    raw = resources.files("py_standard").joinpath("data/ruff-base.toml").read_bytes()
    return tomllib.loads(raw.decode())["lint"]


def normalize(name: str) -> str:
    """PEP 503 package-name normalisation."""
    return re.sub(r"[-_.]+", "-", name).lower()


def toolchain() -> dict[str, str]:
    """The tested tool versions bundled with this tag."""
    raw = resources.files("py_standard").joinpath("data/toolchain.toml").read_bytes()
    return tomllib.loads(raw.decode())["tools"]


class Consumer:
    """A consumer repo directory plus its lazily loaded, cached config files."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self.problems: list[str] = []
        self._cache: dict[Path, dict | None] = {}

    def _load(self, path: Path) -> dict | None:
        """Parsed TOML, or ``None`` if the file is missing or malformed."""
        if path not in self._cache:
            self._cache[path] = self._parse(path)
        return self._cache[path]

    def _parse(self, path: Path) -> dict | None:
        if not path.is_file():
            return None
        try:
            return tomllib.loads(path.read_text())
        except (tomllib.TOMLDecodeError, UnicodeDecodeError) as error:
            shown = path.relative_to(self.path)
            self.problems.append(f"{shown}: not valid TOML ({error})")
            return None

    @property
    def pyproject(self) -> dict | None:
        """``pyproject.toml`` contents, ``None`` if absent or malformed."""
        return self._load(self.path / "pyproject.toml")

    @property
    def lock(self) -> dict | None:
        """``uv.lock`` contents. A missing lock is reported once, here."""
        path = self.path / "uv.lock"
        if self._load(path) is None and not path.is_file():
            message = "uv.lock is missing: cannot check locked tool versions"
            if message not in self.problems:
                self.problems.append(message)
        return self._load(path)

    def ruff_table(self, path: Path) -> dict:
        """The Ruff settings in a ``pyproject.toml`` or ``ruff.toml``-style file."""
        return self.ruff_config(path) or {}

    def ruff_config(self, path: Path) -> dict | None:
        """The Ruff settings, or ``None`` if the file is not a Ruff config.

        A ``pyproject.toml`` without a ``[tool.ruff]`` table and an unreadable file
        are not Ruff configs.
        """
        data = self._load(path)
        if data is None:
            return None
        if path.name == "pyproject.toml":
            return data.get("tool", {}).get("ruff")
        return data
