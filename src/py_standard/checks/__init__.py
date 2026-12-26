"""Independent checks, one failure-mode family per module.

A check module defines ``run(consumer: Consumer) -> list[str]`` returning one message
per failure. Adding a check means adding a module here and listing it below.
"""

from collections.abc import Callable

from py_standard.checks import (
    ruff_rules,
    toolchain_pins,
    ty_scope,
    ty_settings,
    venv_lock,
)
from py_standard.config import Consumer

Check = Callable[[Consumer], list[str]]

CI_CHECKS: list[Check] = [
    ruff_rules.run,
    toolchain_pins.run,
    ty_settings.run,
    ty_scope.run,
]
LOCAL_ONLY_CHECKS: list[Check] = [venv_lock.run]
