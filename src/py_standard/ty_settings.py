"""Canonical ty settings: the single source for the check and the README.

Keys are dotted paths under ``[tool.ty]``. ``UNSET`` means the key must be absent.
"""

from typing import Final


class _Unset:
    def __repr__(self) -> str:
        return "unset"


UNSET: Final = _Unset()

CANONICAL: Final[dict[str, object]] = {
    "terminal.error-on-warning": True,
    "src.include": UNSET,
    "src.exclude": [],
}

# Keys where leaving the setting unset is the same as ty's default. A consumer that
# omits one of these matches the canonical value; only a different value is drift.
DEFAULTS: Final[dict[str, object]] = {"src.exclude": []}
