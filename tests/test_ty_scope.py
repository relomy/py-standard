"""The ty scope check: ty must run, and with no path argument.

Commands here are spelled ``TY`` so that py-standard's own check, which reads
tracked files, never mistakes a test input for a command of this repo.
"""

import subprocess
from pathlib import Path

import pytest

from py_standard.checks import ty_scope
from py_standard.config import Consumer


def _run(root: Path, files: dict[str, str]) -> list[str]:
    for name, text in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text.replace("TY", "ty"))
    return ty_scope.run(Consumer(root))


def _script(root: Path, text: str) -> list[str]:
    return _run(root, {"check.sh": text})


def _workflow(root: Path, steps: str) -> list[str]:
    head = "jobs:\n  test:\n    runs-on: ubuntu-latest\n    steps:\n"
    return _run(root, {".github/workflows/ci.yml": head + steps})


def test_bare_command_fixture_passes(check):
    result = check("ty_scope_bare")
    assert result.code == 0, result.output


def test_command_with_options_fixture_passes(check):
    result = check("ty_scope_options")
    assert result.code == 0, result.output


def test_command_with_paths_fixture_fails_naming_file_and_line(check):
    result = check("ty_scope_paths")
    assert result.code != 0
    assert "scripts/check.sh:3:" in result.output
    assert "src scripts" in result.output
    assert "drop the path" in result.output


def test_no_command_fixture_fails(check):
    result = check("ty_scope_none")
    assert result.code != 0
    assert "no `ty check` command found" in result.output


@pytest.mark.parametrize(
    "command",
    [
        "uv run TY check",
        "uv run --locked TY check --error-on-warning",
        "uvx TY check",
        "uvx TY@1.4.0 check",
        "uv tool run TY check",
        ".venv/bin/TY check",
        '"$VENV/bin/TY" check',
        "TY check --python-version 3.13",
        "TY check --python-version=3.13",
        "TY check --project x --python .venv",
        "TY check --venv .venv --target-version 3.13",
        "TY check --config-file ty.toml --output-format github",
        "TY check -c 'terminal.error-on-warning=true' -vv",
        "TY check -vc terminal.error-on-warning=true",
        "TY check --exclude gen --error all --warn a --ignore b",
        "TY check --extra-search-path lib --typeshed ts --color never",
        "uv run --project x TY check",
        "TY check && ruff check src",
        "TY check; ruff check src",
        "TY check | tee ty.log",
        "TY check > out.txt 2>&1",
        "TY check 2> errors.txt",
        'TY check >> "$GITHUB_STEP_SUMMARY"',
        "TY check &> out.txt",
        "TY check # src is covered",
        'TY check "$@"',
        "TY check $TY_ARGS",
        'TY check "${EXTRA[@]}"',
        "if ! uv run TY check; then echo failed; fi",
        "(cd . && TY check)",
        "out=$(uv run TY check 2>&1)",
        "out=`uv run TY check`",
        "uv run \\\n  TY check \\\n  --error-on-warning",
        "run_step types uv run TY check",
        "echo ${#files[@]}; TY check",
        "TY check $(changed_files)",
    ],
)
def test_command_without_paths_passes(tmp_path, command):
    assert _script(tmp_path, f"#!/bin/sh\n{command}\n") == []


@pytest.mark.parametrize(
    "command",
    [
        "uv run TY check src",
        "uv run --locked TY check --error-on-warning src",
        "uvx TY@1.4.0 check src",
        "TY check .",
        "TY check -- src",
        "TY check --python-version 3.13 src",
        "TY check --error-on-warning tests/test_a.py",
        'TY check "$ROOT/src"',
        "TY check 'my dir'",
        "TY check \\\n  src",
        "true && TY check src",
        "TY check src > out.txt",
        "out=$(TY check src)",
        "echo $#; TY check src",
        "run_step types uv run TY check src",
    ],
)
def test_command_with_a_path_fails(tmp_path, command):
    messages = _script(tmp_path, f"#!/bin/sh\n{command}\n")
    assert len(messages) == 1, messages
    last_line = len(command.split("\n")) + 1
    assert messages[0].split(":")[1] in {"2", str(last_line)}
    assert "drop the path" in messages[0]


@pytest.mark.parametrize(
    "text",
    [
        "# TY check\n",
        "echo TY check src\n",
        'echo "run TY check"\n',
        "printf '%s\\n' 'TY check'\n",
        "pip install TY check-manifest\n",
        "TY --version\n",
    ],
)
def test_text_that_is_not_a_command_does_not_count(tmp_path, text):
    messages = _script(tmp_path, "#!/bin/sh\n" + text)
    assert len(messages) == 1, messages
    assert "no `ty check` command found" in messages[0]


def test_line_number_of_a_continued_command_is_where_it_starts(tmp_path):
    (message,) = _script(tmp_path, "#!/bin/sh\nuv run \\\n  TY check \\\n  src\n")
    assert message.startswith("check.sh:2:")


@pytest.mark.parametrize(
    "line",
    ['bash -c "cd app &&\n  TY check src"', 'echo "don\'t"; x="\n" TY check src'],
)
def test_a_line_shlex_cannot_parse_is_still_read(tmp_path, line):
    (message,) = _script(tmp_path, f"#!/bin/sh\n{line}\n")
    assert message.startswith("check.sh:3:")


def test_unparsable_text_does_not_crash(tmp_path):
    assert _script(tmp_path, "echo 'open\nTY check\nprintf \"x \\") == []


@pytest.mark.parametrize(
    ("name", "text"),
    [
        (".githooks/pre-commit", "#!/bin/sh\nuv run TY check src\n"),
        (".husky/pre-push", "uv run TY check src\n"),
        ("bin/check", "#!/usr/bin/env bash\nuv run TY check src\n"),
        ("check.bash", "uv run TY check src\n"),
        (".github/workflows/ci.yaml", "steps:\n  - run: uv run TY check src\n"),
        (".github/actions/t/action.yml", "steps:\n  - run: uv run TY check src\n"),
    ],
)
def test_every_kind_of_file_is_read(tmp_path, name, text):
    (message,) = _run(tmp_path, {name: text})
    assert message.startswith(f"{name}:")


@pytest.mark.parametrize(
    "name",
    ["README.md", "docs/a.sh.md", "Makefile", "bin/tool", "config/ci.yml"],
)
def test_other_files_are_not_read(tmp_path, name):
    (message,) = _run(tmp_path, {name: "uv run TY check src\n"})
    assert "no `ty check` command found" in message


def test_python_hook_is_not_read_as_shell(tmp_path):
    text = "#!/usr/bin/env python3\nTY check src\n"
    (message,) = _run(tmp_path, {".githooks/pre-commit": text})
    assert "no `ty check` command found" in message


@pytest.mark.parametrize(
    ("steps", "line"),
    [
        ("      - run: uv run TY check src\n", 5),
        ('      - run: "uv run TY check src" # why\n', 5),
        ("      - run: 'uv run TY check src'\n", 5),
        ("      - name: types\n        run: uv run TY check src\n", 6),
        ("      - run: |\n          uv sync\n\n          uv run TY check src\n", 8),
        ("      - run: |-\n          uv run TY check \\\n            src\n", 6),
        ("      - run:\n          uv run TY check src\n", 6),
    ],
)
def test_workflow_run_with_a_path_fails(tmp_path, steps, line):
    messages = _workflow(tmp_path, steps)
    assert len(messages) == 1, messages
    assert messages[0].startswith(f".github/workflows/ci.yml:{line}:")


@pytest.mark.parametrize(
    "steps",
    [
        "      - run: uv run TY check\n",
        "      - run: uv run TY check # src\n",
        "      - run: |\n          uv run TY check\n          ruff check src\n",
        "      - run: uv run TY check\n        env:\n          A: b\n",
        "      - run: TY check --python-version ${{ matrix.python }}\n",
        "      - name: TY check src\n        run: uv run TY check\n",
        "      - name: Don't TY check src\n        run: 'uv run TY check'\n",
        "      # - run: TY check src\n      - run: uv run TY check\n",
    ],
)
def test_workflow_run_without_paths_passes(tmp_path, steps):
    assert _workflow(tmp_path, steps) == []


def test_only_tracked_files_are_read_in_a_git_repo(tmp_path):
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    (tmp_path / "check.sh").write_text("uv run " + "ty check\n")
    (tmp_path / "scratch.sh").write_text("uv run " + "ty check src\n")
    subprocess.run(["git", "-C", str(tmp_path), "add", "check.sh"], check=True)
    assert ty_scope.run(Consumer(tmp_path)) == []


def test_every_offending_command_is_reported(tmp_path):
    messages = _script(tmp_path, "TY check src\nTY check tests\n")
    assert [m.split(":")[1] for m in messages] == ["1", "2"]
