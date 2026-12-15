import pytest

from py_standard.commit_subject import TYPES, main, problem


@pytest.mark.parametrize("type_", TYPES)
def test_every_allowed_type_passes_scoped_and_unscoped(type_):
    assert problem(f"{type_}: do a thing") is None
    assert problem(f"{type_}(core): do a thing") is None


@pytest.mark.parametrize(
    "subject",
    [
        "fix(ruff-rules): skip gitignored paths",
        "chore: bump ruff to 0.17.7",
        "feat(cli): add `--local` flag (#12)",
        "feat: add thing (#1) (#2)",
        "docs: update README.md",
        "Merge pull request #3 from x/y",
        "Merge branch 'main' into feature",
        'Revert "feat: add thing"',
        "fixup! fix(cli): handle empty input",
        "squash! fix: handle empty input",
        "amend! fix: handle empty input",
    ],
)
def test_accepts(subject):
    assert problem(subject) is None


@pytest.mark.parametrize(
    "subject",
    [
        "",
        "add a thing",
        "feature: add a thing",
        "Fix: add a thing",
        "fix(): add a thing",
        "fix(a b): add a thing",
        "fix(a)(b): add a thing",
        "fix:add a thing",
        "fix:  add a thing",
        "fix: Add a thing",
        "fix: add a thing.",
        "fix: add a thing. (#4)",
        "fixup! add a thing",
        "fixup! fixup! fix: add a thing",
        "merge: add a thing",
        "fix: add a thing\nsecond line",
    ],
)
def test_rejects(subject):
    assert problem(subject) is not None


def test_rejection_message_lists_types():
    message = problem("nope")
    assert message
    for type_ in TYPES:
        assert type_ in message


def test_main_subject_argument(capsys):
    assert main(["fix: ok"]) == 0
    assert main(["nope"]) == 1
    assert "allowed types" in capsys.readouterr().err


def test_main_file_uses_first_non_comment_line(tmp_path, capsys):
    msg = tmp_path / "COMMIT_EDITMSG"
    msg.write_text("# comment\nfix(cli): ok\n\nbody line.\n")
    assert main(["--file", str(msg)]) == 0
    msg.write_text("Fix the thing\n")
    assert main(["--file", str(msg)]) == 1
    capsys.readouterr()
