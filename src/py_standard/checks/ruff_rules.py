"""Each Ruff config must list the base rules itself and not switch them off.

The base lives in package data. A consumer copies the codes into its own ``select``
so a reader of the config sees what is enforced; this check verifies they are there.
"""

import os
from pathlib import Path, PurePath

from py_standard.config import RUFF_TOML_NAMES, Consumer, ruff_base

SKIPPED_DIRS = {".git", ".venv", "venv", "node_modules", "__pycache__"}
# Base codes whose family holds one rule: ignoring that rule switches the family off.
SOLE_RULES = {"C901": "C90"}
RUFF_DEFAULTS = ("E4", "E7", "E9", "F")  # what Ruff selects when nothing is set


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


def _setting(table: dict, key: str) -> tuple[str, list[str]] | None:
    """A setting as ``(name, value)``; ``lint.`` wins over the deprecated top level."""
    lint = table.get("lint", {})
    if key in lint:
        return f"lint.{key}", lint[key]
    if key in table:
        return key, table[key]
    return None


def _joined(codes: list[str]) -> str:
    return ", ".join(codes)


def _select_messages(table: dict, base: list[str]) -> list[str]:
    selected = _setting(table, "select")
    if selected is None:
        if "extend" in table:
            return []
        gap = [code for code in base if code not in RUFF_DEFAULTS]
        return [
            "sets neither `select` nor `extend`, so Ruff defaults apply, which lack "
            f"{_joined(gap)}; list the base rules in lint.select"
        ]
    name, value = selected
    missing = [code for code in base if code not in value]
    if not missing:
        return []
    return [f"{name} is missing base rules {_joined(missing)}; add them"]


def _switched_off(entry: str, base: list[str]) -> list[str]:
    """Base codes an ignore entry disables entirely."""
    if entry == "ALL":
        return base
    hit = [c for c in base if entry and c.startswith(entry)]
    if SOLE_RULES.get(entry) in base:
        hit.append(SOLE_RULES[entry])
    return hit


def _ignore_messages(table: dict, base: list[str]) -> list[str]:
    messages: list[str] = []
    for key in ("ignore", "extend-ignore"):
        setting = _setting(table, key)
        if setting is None:
            continue
        name, entries = setting
        for entry in entries:
            hit = _switched_off(entry, base)
            if hit:
                messages.append(
                    f'{name} "{entry}" switches off base rules {_joined(hit)}; remove it'
                )
    return messages


def _complexity_messages(table: dict, cap: int) -> list[str]:
    mccabe = table.get("lint", {}).get("mccabe", table.get("mccabe", {}))
    value = mccabe.get("max-complexity")
    if isinstance(value, int) and value > cap:
        return [f"lint.mccabe.max-complexity is {value}; the base allows at most {cap}"]
    return []


def run(consumer: Consumer) -> list[str]:
    base = ruff_base()
    codes, cap = base["select"], base["mccabe"]["max-complexity"]
    messages: list[str] = []
    for path in _config_files(consumer):
        table = consumer.ruff_config(path)
        if table is None:
            continue
        found = [
            *_select_messages(table, codes),
            *_ignore_messages(table, codes),
            *_complexity_messages(table, cap),
        ]
        shown = path.relative_to(consumer.path)
        messages.extend(f"{shown}: {m}" for m in found)
    return messages
