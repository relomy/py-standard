def test_exact_pins_in_spec_and_lock_pass(check):
    assert check("pass").code == 0


def test_wrong_ruff_in_pyproject_names_tool_source_found_and_expected(check, toolchain):
    result = check("pins_wrong_spec")
    assert result.code != 0
    assert "ruff" in result.output
    assert "spec" in result.output
    assert "==0.17.5" in result.output
    assert toolchain["ruff"] in result.output


def test_loose_specifier_with_different_locked_version_fails(check, toolchain):
    result = check("pins_loose_lock_differs")
    assert result.code != 0
    expected = toolchain["ruff"]
    assert f"ruff (lock): found 0.17.4, expected {expected}" in result.output


def test_wrong_ty_in_lock_fails(check, toolchain):
    result = check("pins_ty_lock_wrong")
    assert result.code != 0
    expected = toolchain["ty"]
    assert f"ty (lock): found 1.2.0, expected {expected}" in result.output


def test_tool_missing_from_lock_is_reported(check, toolchain):
    result = check("pins_xenon_missing_in_lock")
    assert result.code != 0
    expected = toolchain["xenon"]
    assert f"xenon (lock): not found, expected {expected}" in result.output


def test_each_mismatch_is_one_message(check):
    result = check("pins_wrong_spec")
    assert len([line for line in result.output.splitlines() if "(spec)" in line]) == 1
