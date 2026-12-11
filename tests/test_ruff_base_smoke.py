"""Smoke test of the vendored Ruff base, run on the pinned toolchain (ruff 0.17.6).

Each test builds a consumer-shaped directory in tmp_path that extends the real
.py-standard/ruff-base.toml, then runs ruff as a black box. Samples live under
tests/smoke/ as .txt so this repo's own lint does not pick them up.
"""

import json
import shutil
import subprocess
from pathlib import Path

REPO = Path(__file__).parent.parent
SAMPLES = Path(__file__).parent / "smoke"
BASE = REPO / ".py-standard" / "ruff-base.toml"
FAMILIES = ["E4", "E7", "E9", "F", "I", "C90", "UP", "B"]
EXTRA = "T20"  # flake8-print: not in the base


def make_consumer(tmp_path: Path, config: str, *samples: str) -> Path:
    (tmp_path / ".py-standard").mkdir()
    shutil.copy(BASE, tmp_path / ".py-standard" / "ruff-base.toml")
    (tmp_path / "pyproject.toml").write_text(
        '[tool.ruff]\nextend = ".py-standard/ruff-base.toml"\n' + config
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
    consumer = make_consumer(tmp_path, "", "bad")
    # E9 has no syntax-level code in ruff 0.17.6; E902 (unreadable file) is its code.
    codes = ruff(consumer, "bad.py", "missing.py")
    assert families_hit(codes) == set(FAMILIES)


def test_good_sample_is_clean(tmp_path):
    consumer = make_consumer(tmp_path, "", "good")
    assert ruff(consumer) == []


def test_extend_select_adds_extra_and_keeps_base(tmp_path):
    consumer = make_consumer(
        tmp_path, f'[tool.ruff.lint]\nextend-select = ["{EXTRA}"]\n', "bad"
    )
    codes = ruff(consumer, "bad.py", "missing.py")
    assert any(c.startswith(EXTRA) for c in codes)
    assert families_hit(codes) == set(FAMILIES)


def test_select_replaces_base_and_drops_families(tmp_path):
    # This is why the check bans `select`: it silently drops the base.
    consumer = make_consumer(
        tmp_path, f'[tool.ruff.lint]\nselect = ["{EXTRA}"]\n', "bad"
    )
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
