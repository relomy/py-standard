"""Black-box harness: run the check command against fixture consumer directories.

Tests take the ``check`` fixture, a callable that runs the console command against
fixture names (or absolute directories) and returns a ``Result``. ``fixtures_dir``
is the directory holding the fixture consumers.
"""

import subprocess
import sys
from collections.abc import Callable
from pathlib import Path
from typing import NamedTuple

import pytest

FIXTURES = Path(__file__).parent / "fixtures"


class Result(NamedTuple):
    code: int
    output: str


def run_check(*consumers: str | Path, args: tuple[str, ...] = ()) -> Result:
    """Run the check command against fixture names or explicit consumer directories."""
    dirs = [str(FIXTURES / name) for name in map(str, consumers)]
    proc = subprocess.run(
        [sys.executable, "-m", "py_standard.cli", *args, *dirs],
        capture_output=True,
        text=True,
        check=False,
    )
    return Result(proc.returncode, proc.stdout + proc.stderr)


@pytest.fixture
def check() -> Callable[..., Result]:
    return run_check


@pytest.fixture
def fixtures_dir() -> Path:
    return FIXTURES
