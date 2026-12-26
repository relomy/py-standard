"""Black-box harness: run the check command against fixture consumer directories.

Tests take the ``check`` fixture, a callable that runs the console command against
fixture names (or absolute directories) and returns a ``Result``. ``fixtures_dir``
is the directory holding the fixture consumers.

Fixture files spell the tool pins as ``@ruff@``, ``@ty@`` and ``@xenon@``. They are
substituted from ``toolchain.toml`` into a temporary copy of ``tests/fixtures``, so a
toolchain bump never edits a fixture. ``@TY@`` in a script or workflow is filled with
``ty``, so a fixture command that names paths is not read as one of this repo's own.
"""

import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
from collections.abc import Callable
from pathlib import Path
from typing import NamedTuple

import pytest

REPO = Path(__file__).parent.parent
TOOLCHAIN: dict[str, str] = tomllib.loads(
    (REPO / "src/py_standard/data/toolchain.toml").read_text()
)["tools"]
_TMP = tempfile.TemporaryDirectory(prefix="py-standard-fixtures-")
FIXTURES = Path(_TMP.name) / "fixtures"


def _materialize(source: Path, target: Path) -> None:
    """Copy the fixture tree, replacing ``@tool@`` tokens with the pinned versions."""
    shutil.copytree(source, target)
    for path in target.rglob("*"):
        if path.suffix in {".toml", ".lock", ".sh", ".yml"} and path.is_file():
            text = path.read_text()
            path.write_text(
                re.sub(
                    r"@(\w+)@",
                    lambda m: {**TOOLCHAIN, "TY": "ty"}.get(m[1], m[0]),
                    text,
                )
            )


_materialize(Path(__file__).parent / "fixtures", FIXTURES)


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


@pytest.fixture(scope="session")
def toolchain() -> dict[str, str]:
    return TOOLCHAIN
