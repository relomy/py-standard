import shutil
import subprocess
from pathlib import Path

from conftest import FIXTURES

REPO = Path(__file__).parent.parent


def test_passing_consumer_exits_zero(check):
    assert check("pass").code == 0


def test_consumer_line_length_override_passes(check):
    assert check("line_length_override").code == 0


def test_multiple_failures_all_reported_in_one_run(check):
    result = check("select_missing", "no_select_no_extend")
    assert result.code != 0
    assert "select_missing:" in result.output
    assert "no_select_no_extend:" in result.output


def test_uvx_from_checkout_runs_against_fixture(check, tmp_path):
    consumer = tmp_path / "consumer"
    shutil.copytree(FIXTURES / "pass", consumer)
    proc = subprocess.run(
        ["uvx", "--from", str(REPO), "py-standard-check", str(consumer)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
