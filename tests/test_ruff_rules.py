"""The consumer lists the base rules in its own Ruff config; the check verifies them."""

import re
import subprocess

import pytest


def lines(result):
    """Output lines with the fixtures directory stripped from the consumer prefix."""
    return re.sub(r"/\S*/fixtures/", "", result.output).strip().splitlines()


def test_select_missing_base_codes_names_them_in_one_message(check):
    result = check("select_missing")
    assert result.code != 0
    assert lines(result) == [
        "select_missing: pyproject.toml: lint.extend-select is missing base rules C90, UP; add them"
    ]


def test_top_level_select_is_checked(check):
    result = check("select_missing_top_level")
    assert result.code != 0
    assert (
        "pyproject.toml: extend-select is missing base rules B; add them"
        in result.output
    )


def test_extra_codes_extend_select_and_lower_complexity_pass(check):
    assert check("extra_rules_ok").code == 0


def test_select_is_banned_because_it_replaces_ruff_defaults(check):
    result = check("select_banned")
    assert result.code != 0
    assert lines(result) == [
        (
            "select_banned: pyproject.toml: lint.select replaces Ruff's default rules; "
            "use extend-select"
        ),
        (
            "select_banned: pyproject.toml: sets neither `extend` nor `extend-select`; "
            "list the base rules in lint.extend-select"
        ),
    ]


def test_top_level_select_is_banned_too(check, tmp_path):
    (tmp_path / "ruff.toml").write_text(
        'select = ["E"]\n[lint]\nextend-select = '
        '["E4", "E7", "E9", "F", "I", "C90", "UP", "B"]\n'
    )
    output = check(tmp_path).output
    assert (
        "ruff.toml: select replaces Ruff's default rules; use extend-select" in output
    )
    assert "missing base rules" not in output


def test_no_extend_select_and_no_extend_reports_the_missing_base(check):
    result = check("no_select_no_extend")
    assert result.code != 0
    assert lines(result) == [
        (
            "no_select_no_extend: pyproject.toml: lint.extend-select is missing base "
            "rules E4, E7, E9, F, I, C90, UP, B; add them"
        )
    ]


def test_extend_stands_in_for_extend_select(check):
    assert check("extend_inherits").code == 0


def test_nested_config_is_checked(check):
    result = check("nested_missing_select")
    assert result.code != 0
    assert (
        "services/api/ruff.toml: lint.extend-select is missing base rules"
        in result.output
    )


def test_nested_config_with_neither_extend_select_nor_extend_fails(check):
    result = check("nested_no_select_no_extend")
    assert result.code != 0
    assert lines(result) == [
        (
            "nested_no_select_no_extend: services/api/ruff.toml: sets neither `extend` "
            "nor `extend-select`; list the base rules in lint.extend-select"
        )
    ]


def test_ignoring_a_whole_family_is_flagged_per_entry(check):
    result = check("ignore_family")
    assert result.code != 0
    assert lines(result) == [
        'ignore_family: pyproject.toml: lint.ignore "B" switches off base rules B; remove it',
        (
            'ignore_family: pyproject.toml: lint.extend-ignore "U" switches off base rules UP; '
            "remove it"
        ),
    ]


def test_ignore_all_is_flagged(check):
    result = check("ignore_all")
    assert result.code != 0
    assert 'lint.extend-ignore "ALL" switches off base rules' in result.output


def test_specific_ignores_and_per_file_ignores_pass(check):
    assert check("ignore_specific_ok").code == 0
    # a bare ruff.toml fixture: only the Ruff check is under test, not pins or ty
    assert "ruff.toml" not in check("per_file_ignores_ok").output


@pytest.mark.parametrize(
    ("entry", "flagged"),
    [
        ("E", True),
        ("E4", True),
        ("C9", True),
        ("C90", True),
        ("C901", True),
        ("B905", False),
        ("PLR0913", False),
    ],
)
def test_ignore_prefix_of_a_base_code_is_flagged(check, tmp_path, entry, flagged):
    (tmp_path / "ruff.toml").write_text(
        '[lint]\nextend-select = ["E4", "E7", "E9", "F", "I", "C90", "UP", "B"]\n'
        f'ignore = ["{entry}"]\n'
    )
    assert ("switches off base rules" in check(tmp_path).output) is flagged


def test_complexity_above_ten_is_flagged(check):
    result = check("mccabe_too_high")
    assert result.code != 0
    assert lines(result) == [
        (
            "mccabe_too_high: pyproject.toml: lint.mccabe.max-complexity is 11; "
            "the base allows at most 10"
        )
    ]


def test_complexity_below_ten_passes(check):
    assert check("mccabe_ok").code == 0


def test_pyproject_without_ruff_table_is_not_a_ruff_config(check):
    assert check("no_ruff_table_skipped").code == 0


def test_ruff_toml_consumer_config_is_checked(check, tmp_path):
    (tmp_path / "ruff.toml").write_text("line-length = 100\n")
    assert "ruff.toml: sets neither" in check(tmp_path).output


def test_nested_config_in_extend_excluded_directory_is_not_flagged(check):
    assert check("excluded_dir").code == 0


def test_nested_config_matching_an_exclude_glob_is_not_flagged(check):
    assert check("excluded_glob").code == 0


def test_star_does_not_cross_directory_separators(check):
    result = check("exclude_star_nested")
    assert result.code != 0
    assert "a/vendor_x/b/ruff.toml" in result.output


def test_double_star_exclude_matches_at_any_depth(check):
    assert check("exclude_double_star").code == 0


@pytest.mark.parametrize("entry", ["PYI", "S", "PL", "SIM"])
def test_ignoring_a_bare_family_is_flagged(check, tmp_path, entry):
    (tmp_path / "ruff.toml").write_text(
        '[lint]\nextend-select = ["E4", "E7", "E9", "F", "I", "C90", "UP", "B"]\n'
        f'extend-ignore = ["{entry}"]\n'
    )
    assert (
        f'ruff.toml: lint.extend-ignore "{entry}" has no rule number, so it switches '
        "off a whole family, including Ruff's default rules; name specific codes"
    ) in check(tmp_path).output


BAD_CONFIG = "line-length = 100\n"
GOOD_CONFIG = '[lint]\nextend-select = ["E4", "E7", "E9", "F", "I", "C90", "UP", "B"]\n'


def _git_consumer(path, ignore):
    """A git repo with a passing root config, a failing nested one under ``ignore``."""
    subprocess.run(["git", "init", "-q", str(path)], check=True)
    (path / "ruff.toml").write_text(GOOD_CONFIG)
    (path / ".gitignore").write_text(ignore)
    (path / ".claude/worktrees/a").mkdir(parents=True)
    (path / ".claude/worktrees/a/pyproject.toml").write_text(
        "[tool.ruff]\n" + BAD_CONFIG
    )
    (path / "ignored_file").mkdir()
    (path / "ignored_file/ruff.toml").write_text(BAD_CONFIG)


def test_gitignored_directory_is_not_scanned(check, tmp_path):
    _git_consumer(tmp_path, ".claude/\n")
    assert "worktrees" not in check(tmp_path).output


def test_gitignored_config_file_is_not_scanned(check, tmp_path):
    _git_consumer(tmp_path, ".claude/\nignored_file/ruff.toml\n")
    assert "ignored_file" not in check(tmp_path).output


def test_untracked_unignored_directory_is_still_scanned(check, tmp_path):
    _git_consumer(tmp_path, "")
    assert ".claude/worktrees/a/pyproject.toml" in check(tmp_path).output


def test_outside_git_gitignore_is_not_consulted(check, tmp_path):
    (tmp_path / "ruff.toml").write_text(GOOD_CONFIG)
    (tmp_path / ".gitignore").write_text("sub/\n")
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub/ruff.toml").write_text(BAD_CONFIG)
    assert "sub/ruff.toml" in check(tmp_path).output
