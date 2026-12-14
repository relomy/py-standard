"""Each Ruff config adds the base rules to Ruff's defaults and does not switch them off.

The base lives in package data. A consumer copies the codes into its own
``extend-select`` so a reader of the config sees what is enforced on top of Ruff's
default rules; this check verifies they are there. ``select`` is banned because it
replaces Ruff's defaults.
"""

import os
import subprocess
from pathlib import Path, PurePath

from py_standard.config import RUFF_TOML_NAMES, Consumer, ruff_base

SKIPPED_DIRS = {".git", ".venv", "venv", "node_modules", "__pycache__"}
# Base codes whose family holds one rule: ignoring that rule switches the family off.
SOLE_RULES = {"C901": "C90"}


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


def _gitignored(root: Path) -> set[str]:
    """Untracked paths git ignores under ``root``, relative to it (``/``-separated).

    Ruff skips gitignored paths (``respect-gitignore`` defaults to true), so the walk
    does too. Git is the source of truth: it applies nested ``.gitignore`` files,
    ``.git/info/exclude`` and the global excludes file. ``--directory`` collapses a
    wholly ignored directory to one entry. Outside a git work tree, or without git,
    nothing is ignored.
    """
    try:
        proc = subprocess.run(
            [
                "git",
                "ls-files",
                "--others",
                "--ignored",
                "--exclude-standard",
                "--directory",
                "-z",
            ],
            cwd=root,
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError:
        return set()
    if proc.returncode != 0:
        return set()
    return {entry.rstrip("/") for entry in proc.stdout.split("\0") if entry}


def _config_files(consumer: Consumer) -> list[Path]:
    patterns = _root_excludes(consumer)
    ignored = _gitignored(consumer.path)
    found: list[Path] = []
    for root, dirs, files in os.walk(consumer.path):
        rel_root = Path(root).relative_to(consumer.path)
        dirs[:] = sorted(
            d
            for d in dirs
            if d not in SKIPPED_DIRS
            and (rel_root / d).as_posix() not in ignored
            and not _is_excluded((rel_root / d).as_posix(), patterns)
        )
        found.extend(
            Path(root, f)
            for f in sorted(files)
            if f in RUFF_TOML_NAMES | {"pyproject.toml"}
            and (rel_root / f).as_posix() not in ignored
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
    messages: list[str] = []
    banned = _setting(table, "select")
    if banned is not None:
        messages.append(f"{banned[0]} replaces Ruff's default rules; use extend-select")
    if "extend" in table:
        return messages  # inherits; the parent is checked on its own
    extended = _setting(table, "extend-select")
    if extended is None:
        messages.append(
            "sets neither `extend` nor `extend-select`; "
            "list the base rules in lint.extend-select"
        )
        return messages
    name, value = extended
    missing = [code for code in base if code not in value]
    if missing:
        messages.append(f"{name} is missing base rules {_joined(missing)}; add them")
    return messages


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
            elif not any(ch.isdigit() for ch in entry):
                messages.append(
                    f'{name} "{entry}" has no rule number, so it switches off a whole '
                    "family, including Ruff's default rules; name specific codes"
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
    codes, cap = base["extend-select"], base["mccabe"]["max-complexity"]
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
