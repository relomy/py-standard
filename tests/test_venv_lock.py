import shutil
from pathlib import Path

from conftest import TOOLCHAIN

LOCAL = ("--local",)


def _consumer(
    fixtures_dir: Path, tmp_path: Path, installed: dict[str, str] | None
) -> Path:
    """Copy the passing fixture; add a fake .venv holding only dist-info metadata."""
    consumer = tmp_path / "consumer"
    shutil.copytree(fixtures_dir / "pass", consumer)
    if installed is not None:
        site = consumer / ".venv" / "lib" / "python3.13" / "site-packages"
        for name, version in installed.items():
            (site / f"{name}-{version}.dist-info").mkdir(parents=True)
    return consumer


MATCHING = dict(TOOLCHAIN)


def test_ci_mode_passes_without_a_venv(check, fixtures_dir, tmp_path):
    consumer = _consumer(fixtures_dir, tmp_path, None)
    assert check(str(consumer)).code == 0


def test_ci_mode_ignores_a_stale_venv(check, fixtures_dir, tmp_path):
    consumer = _consumer(fixtures_dir, tmp_path, {**MATCHING, "ruff": "0.15.0"})
    assert check(str(consumer)).code == 0


def test_local_mode_passes_when_venv_matches_lock(check, fixtures_dir, tmp_path):
    assert check(_consumer(fixtures_dir, tmp_path, MATCHING), args=LOCAL).code == 0


def test_local_mode_names_tool_installed_and_locked_versions(
    check, fixtures_dir, tmp_path
):
    result = check(
        _consumer(fixtures_dir, tmp_path, {**MATCHING, "ty": "1.2.0"}), args=LOCAL
    )
    assert result.code != 0
    assert f".venv: ty installed 1.2.0, uv.lock has {TOOLCHAIN['ty']}" in result.output
    assert "uv sync" in result.output


def test_local_mode_names_tool_missing_from_venv(check, fixtures_dir, tmp_path):
    result = check(
        _consumer(
            fixtures_dir, tmp_path, {"ruff": TOOLCHAIN["ruff"], "ty": TOOLCHAIN["ty"]}
        ),
        args=LOCAL,
    )
    assert result.code != 0
    assert f".venv: xenon not installed, uv.lock has {TOOLCHAIN['xenon']}" in (
        result.output
    )
    assert "uv sync" in result.output


def test_local_mode_fails_clearly_without_a_venv(check, fixtures_dir, tmp_path):
    result = check(_consumer(fixtures_dir, tmp_path, None), args=LOCAL)
    assert result.code != 0
    assert ".venv is missing" in result.output
    assert "uv sync" in result.output
