"""Independent checks, one failure-mode family per module.

A check module defines ``run(consumer: Consumer) -> list[str]`` returning one message
per failure. Adding a check means adding a module here and listing it below.
"""

from collections.abc import Callable

from py_standard.checks import (
    select_ban,
    toolchain_pins,
    ty_settings,
    vendored_base,
    venv_lock,
)
from py_standard.config import Consumer

Check = Callable[[Consumer], list[str]]

CI_CHECKS: list[Check] = [
    select_ban.run,
    toolchain_pins.run,
    ty_settings.run,
    vendored_base.run,
]
LOCAL_ONLY_CHECKS: list[Check] = [venv_lock.run]
