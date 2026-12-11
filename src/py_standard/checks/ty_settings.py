"""The consumer's ``[tool.ty]`` table must match the canonical ty settings."""

import json

from py_standard.config import Consumer
from py_standard.ty_settings import CANONICAL, DEFAULTS, UNSET


def _lookup(table: object, dotted: str) -> object:
    for part in dotted.split("."):
        if not isinstance(table, dict) or part not in table:
            return UNSET
        table = table[part]
    return table


def _show(value: object) -> str:
    return "unset" if value is UNSET else json.dumps(value)


def _effective(ty: dict, key: str) -> object:
    """The consumer's value, with an unset key read as ty's default if it has one."""
    actual = _lookup(ty, key)
    return DEFAULTS.get(key, UNSET) if actual is UNSET else actual


def run(consumer: Consumer) -> list[str]:
    ty = (consumer.pyproject or {}).get("tool", {}).get("ty", {})
    return [
        f"[tool.ty] {key}: consumer {_show(actual)}, canonical {_show(expected)}"
        for key, expected in CANONICAL.items()
        if (actual := _effective(ty, key)) != expected
    ]
