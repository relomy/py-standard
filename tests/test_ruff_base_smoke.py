"""Smoke test of the bundled Ruff base, run on the pinned toolchain (ruff 0.17.6).

Each test builds a consumer-shaped directory in tmp_path whose `lint.select` lists the
bundled base codes inline, then runs ruff as a black box. Samples live under
tests/smoke/ as .txt so this repo's own lint does not pick them up.
"""

import json
import shutil
import subprocess
import tomllib
from pathlib import Path

REPO = Path(__file__).parent.parent
SAMPLES = Path(__file__).parent / "smoke"
BASE = tomllib.loads((REPO / "src/py_standard/data/ruff-base.toml").read_text())["lint"]
FAMILIES = BASE["select"]
EXTRA = "T20"  # flake8-print: not in the base


def make_consumer(
    tmp_path: Path, *samples: str, select: list[str] = FAMILIES, extra: str = ""
) -> Path:
    """A consumer whose own config lists `select`, as the check requires."""
    (tmp_path / "pyproject.toml").write_text(
        f"[tool.ruff.lint]\nselect = {json.dumps(select)}\n{extra}\n"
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
    )
    return [d["code"] for d in json.loads(proc.stdout) if d["code"]]


def families_hit(codes: list[str]) -> set[str]:
    return {f for f in FAMILIES if any(c.startswith(f) for c in codes)}


def test_ruff_is_pinned_to_tested_version():
    proc = subprocess.run(
        ["uv", "run", "--project", str(REPO), "ruff", "--version"],
        capture_output=True,
        text=True,
    )
    assert proc.stdout.strip() == "ruff 0.17.6"


def test_bad_sample_fires_every_base_family(tmp_path):
    consumer = make_consumer(tmp_path, "bad")
    # E9 has no syntax-level code in ruff 0.17.6; E902 (unreadable file) is its code.
    codes = ruff(consumer, "bad.py", "missing.py")
    assert families_hit(codes) == set(FAMILIES)


def test_good_sample_is_clean(tmp_path):
    consumer = make_consumer(tmp_path, "good")
    assert ruff(consumer) == []


def test_extend_select_adds_extra_and_keeps_base(tmp_path):
    consumer = make_consumer(tmp_path, "bad", extra=f'extend-select = ["{EXTRA}"]')
    codes = ruff(consumer, "bad.py", "missing.py")
    assert any(c.startswith(EXTRA) for c in codes)
    assert families_hit(codes) == set(FAMILIES)


def test_select_without_base_codes_drops_families(tmp_path):
    # This is why the check requires every base code in `select`.
    consumer = make_consumer(tmp_path, "bad", select=[EXTRA])
    codes = ruff(consumer, "bad.py", "missing.py")
    assert any(c.startswith(EXTRA) for c in codes)
    assert families_hit(codes) <= {"E9"}  # only the IO error survives


def test_check_installs_and_runs_via_uvx_from_checkout(tmp_path):
    consumer = tmp_path / "consumer"
    shutil.copytree(Path(__file__).parent / "fixtures" / "pass", consumer)
    proc = subprocess.run(
        ["uvx", "--from", str(REPO), "py-standard-check", str(consumer)],
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
