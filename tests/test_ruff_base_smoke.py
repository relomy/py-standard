"""Smoke test of the bundled Ruff base, run on the pinned toolchain.

Each test builds a consumer-shaped directory in tmp_path whose `lint.extend-select`
lists the bundled base codes inline, on top of Ruff's own defaults, then runs ruff as a black box. Samples live under
tests/smoke/ as .txt so this repo's own lint does not pick them up.
"""

import json
import shutil
import subprocess
import tomllib
from pathlib import Path

from conftest import FIXTURES, TOOLCHAIN

REPO = Path(__file__).parent.parent
SAMPLES = Path(__file__).parent / "smoke"
BASE = tomllib.loads((REPO / "src/py_standard/data/ruff-base.toml").read_text())["lint"]
FAMILIES = BASE["extend-select"]
EXTRA = "T20"  # flake8-print: not in the base
DEFAULT_ONLY = "PLW1510"  # a Ruff default rule outside the base families


def make_consumer(
    tmp_path: Path,
    *samples: str,
    key: str = "extend-select",
    codes: list[str] = FAMILIES,
    extra: str = "",
) -> Path:
    """A consumer whose own config lists the base in `extend-select`, as the check wants."""
    (tmp_path / "pyproject.toml").write_text(
        f"[tool.ruff.lint]\n{key} = {json.dumps(codes)}\n{extra}\n"
        f"[tool.ruff.lint.mccabe]\nmax-complexity = {BASE['mccabe']['max-complexity']}\n"
    )
    for sample in samples:
        shutil.copy(SAMPLES / f"{sample}.txt", tmp_path / f"{sample}.py")
    return tmp_path


def ruff(consumer: Path, *paths: str) -> list[str]:
    proc = subprocess.run(
        ["uv", "run", "--project", str(REPO), "ruff", "check", "--no-cache"]
        + ["--output-format", "json", *(paths or (".",))],
        cwd=consumer,
        capture_output=True,
        text=True,
        check=False,
    )
    return [d["code"] for d in json.loads(proc.stdout) if d["code"]]


def families_hit(codes: list[str]) -> set[str]:
    return {f for f in FAMILIES if any(c.startswith(f) for c in codes)}


def test_ruff_is_pinned_to_tested_version():
    proc = subprocess.run(
        ["uv", "run", "--project", str(REPO), "ruff", "--version"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.stdout.strip() == f"ruff {TOOLCHAIN['ruff']}"


def test_bad_sample_fires_every_base_family(tmp_path):
    consumer = make_consumer(tmp_path, "bad")
    # E9 has no syntax-level code in the pinned ruff; E902 (unreadable file) is its code.
    codes = ruff(consumer, "bad.py", "missing.py")
    assert families_hit(codes) == set(FAMILIES)


def test_good_sample_is_clean(tmp_path):
    consumer = make_consumer(tmp_path, "good")
    assert ruff(consumer) == []


def test_extra_codes_in_extend_select_keep_base(tmp_path):
    consumer = make_consumer(tmp_path, "bad", codes=[*FAMILIES, EXTRA])
    codes = ruff(consumer, "bad.py", "missing.py")
    assert any(c.startswith(EXTRA) for c in codes)
    assert families_hit(codes) == set(FAMILIES)


def test_extend_select_keeps_ruff_defaults(tmp_path):
    consumer = make_consumer(tmp_path, "defaults")
    assert ruff(consumer) == [DEFAULT_ONLY]


def test_select_replaces_ruff_defaults_and_base(tmp_path):
    # This is why the check bans `select`: it drops Ruff's defaults and the families.
    consumer = make_consumer(tmp_path, "bad", "defaults", key="select", codes=[EXTRA])
    codes = ruff(consumer, "bad.py", "defaults.py", "missing.py")
    assert any(c.startswith(EXTRA) for c in codes)
    assert DEFAULT_ONLY not in codes
    assert families_hit(codes) <= {"E9"}  # only the IO error survives


def test_check_installs_and_runs_via_uvx_from_checkout(tmp_path):
    consumer = tmp_path / "consumer"
    shutil.copytree(FIXTURES / "pass", consumer)
    proc = subprocess.run(
        ["uvx", "--from", str(REPO), "py-standard-check", str(consumer)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
