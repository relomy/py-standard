def test_canonical_ty_settings_pass(check):
    assert check("ty_canonical").code == 0


def test_error_on_warning_off_names_key_and_both_values(check):
    result = check("ty_warning_off")
    assert result.code != 0
    assert "terminal.error-on-warning" in result.output
    assert "consumer false" in result.output
    assert "canonical true" in result.output


def test_include_narrowing_scope_is_reported_per_key(check):
    result = check("ty_include")
    assert result.code != 0
    assert "src.include" in result.output
    assert 'consumer ["src"]' in result.output
    assert "canonical unset" in result.output
    assert "terminal.error-on-warning" not in result.output


def test_extra_non_canonical_key_passes(check):
    assert check("ty_extra_key").code == 0


def test_missing_ty_table_reports_every_canonical_key(check):
    result = check("ty_missing_table")
    assert result.code != 0
    assert "terminal.error-on-warning: consumer unset, canonical true" in result.output
    assert "src.exclude" not in result.output


def test_unset_src_exclude_equals_canonical_default_and_passes(check):
    assert check("ty_exclude_unset").code == 0


def test_different_src_exclude_is_drift(check):
    result = check("ty_exclude_different")
    assert result.code != 0
    assert 'src.exclude: consumer ["gen"], canonical []' in result.output
