import shutil
import subprocess
from importlib.metadata import version
from pathlib import Path

REPO = Path(__file__).parent.parent


def test_passing_consumer_exits_zero(check):
    assert check("pass").code == 0


def test_consumer_line_length_override_passes(check):
    assert check("line_length_override").code == 0


def test_edited_base_reports_difference_from_bundled_version(check):
    result = check("edited_base")
    assert result.code != 0
    assert (
        f"differs from the base bundled with py-standard v{version('py-standard')}"
        in result.output
    )


def test_multiple_failures_all_reported_in_one_run(check):
    result = check("edited_base", "edited_base_2")
    assert result.code != 0
    assert "edited_base:" in result.output
    assert "edited_base_2:" in result.output


def test_missing_base_is_reported(check, tmp_path):
    (tmp_path / "pyproject.toml").write_text("")
    result = check(tmp_path)
    assert result.code != 0
    assert "ruff-base.toml is missing" in result.output


def test_uvx_from_checkout_runs_against_fixture(check, tmp_path):
    consumer = tmp_path / "consumer"
    shutil.copytree(REPO / "tests/fixtures/pass", consumer)
    proc = subprocess.run(
        ["uvx", "--from", str(REPO), "py-standard-check", str(consumer)],
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
