"""Shared config loading: every check reads the consumer's files the same way."""


def test_malformed_pyproject_is_one_clear_message_naming_the_file(check):
    result = check("malformed_pyproject")
    assert result.code != 0
    assert "Traceback" not in result.output
    lines = [line for line in result.output.splitlines() if "pyproject.toml" in line]
    assert len([line for line in lines if "not valid TOML" in line]) == 1


def test_malformed_pyproject_is_reported_once_in_local_mode(check):
    result = check("malformed_pyproject", args=("--local",))
    assert "Traceback" not in result.output
    assert result.output.count("not valid TOML") == 1


def test_missing_lock_is_reported_once_in_local_mode(check, tmp_path):
    (tmp_path / "pyproject.toml").write_text("")
    (tmp_path / ".venv").mkdir()
    result = check(tmp_path, args=("--local",))
    assert result.output.count("uv.lock is missing") == 1
