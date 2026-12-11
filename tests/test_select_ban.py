def test_select_fails_and_names_extend_select(check):
    result = check("select_ban")
    assert result.code != 0
    assert "extend-select" in result.output


def test_per_file_ignores_fails_and_names_extend_per_file_ignores(check):
    result = check("per_file_ignores_ban")
    assert result.code != 0
    assert "extend-per-file-ignores" in result.output


def test_extend_forms_and_line_length_pass(check):
    assert check("extend_only").code == 0


def test_both_violations_yield_two_messages_in_one_run(check):
    result = check("both_ban")
    assert result.code != 0
    lines = result.output.strip().splitlines()
    assert len(lines) == 2
    assert any("extend-select" in line for line in lines)
    assert any("extend-per-file-ignores" in line for line in lines)


def test_ruff_toml_consumer_config_is_checked(check):
    # per_file_ignores_ban uses ruff.toml rather than pyproject.toml
    assert "per-file-ignores" in check("per_file_ignores_ban").output


def test_nested_config_in_extend_excluded_directory_is_not_flagged(check):
    assert check("excluded_dir").code == 0


def test_nested_config_matching_an_exclude_glob_is_not_flagged(check):
    assert check("excluded_glob").code == 0


def test_nested_directory_config_is_checked(check):
    result = check("nested_ban")
    assert result.code != 0
    assert "extend-select" in result.output
    assert "services/api/ruff.toml" in result.output


def test_star_does_not_cross_directory_separators(check):
    result = check("exclude_star_nested")
    assert result.code != 0
    assert "a/vendor_x/b/ruff.toml" in result.output


def test_double_star_exclude_matches_at_any_depth(check):
    assert check("exclude_double_star").code == 0
