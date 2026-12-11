"""Consumer Ruff config must use the ``extend-`` forms, never ``select`` or ``per-file-ignores``.

A child ``select`` or ``per-file-ignores`` replaces the base value instead of adding to it.
"""

import os
from pathlib import Path, PurePath

from py_standard.config import RUFF_TOML_NAMES, Consumer

BANNED = {
    "select": "extend-select",
    "per-file-ignores": "extend-per-file-ignores",
}
SKIPPED_DIRS = {".git", ".venv", "venv", "node_modules", ".py-standard", "__pycache__"}


def _root_ruff_table(consumer: Consumer) -> dict:
    """The root config Ruff would use: ``.ruff.toml``, ``ruff.toml``, then pyproject."""
    for name in (".ruff.toml", "ruff.toml"):
        if (consumer.path / name).is_file():
            return consumer.ruff_table(consumer.path / name)
    return consumer.ruff_table(consumer.path / "pyproject.toml")


def _root_excludes(consumer: Consumer) -> list[str]:
    """Patterns from the consumer root config's ``exclude`` and ``extend-exclude``."""
    table = _root_ruff_table(consumer)
    patterns = [*table.get("exclude", []), *table.get("extend-exclude", [])]
    return [p.strip().removeprefix("./").rstrip("/") for p in patterns]


def _is_excluded(rel: str, patterns: list[str]) -> bool:
    """Glob match against the path relative to the root; ``*`` stays within a segment."""
    return any(PurePath(rel).full_match(p) for p in patterns)


def _config_files(consumer: Consumer) -> list[Path]:
    patterns = _root_excludes(consumer)
    found: list[Path] = []
    for root, dirs, files in os.walk(consumer.path):
        rel_root = Path(root).relative_to(consumer.path)
        dirs[:] = sorted(
            d
            for d in dirs
            if d not in SKIPPED_DIRS
            and not _is_excluded((rel_root / d).as_posix(), patterns)
        )
        found.extend(
            Path(root, f)
            for f in sorted(files)
            if f in RUFF_TOML_NAMES | {"pyproject.toml"}
            and not _is_excluded((rel_root / f).as_posix(), patterns)
        )
    return found


def run(consumer: Consumer) -> list[str]:
    messages: list[str] = []
    for path in _config_files(consumer):
        table = consumer.ruff_table(path)
        scopes = {"": table, "lint.": table.get("lint", {})}
        for prefix, scope in scopes.items():
            for key, replacement in BANNED.items():
                if key in scope:
                    messages.append(
                        f"{path.relative_to(consumer.path)}: `{prefix}{key}` replaces the "
                        f"base instead of adding to it; use `{prefix}{replacement}`"
                    )
    return messages
