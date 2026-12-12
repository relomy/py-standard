"""The README's generated sections must match the bundled data.

Each section sits between ``<!-- sync:NAME -->`` and ``<!-- /sync:NAME -->`` markers and
holds a fenced TOML block (or, for ``ty-unset``, a list of inline-code keys). The
test parses the README and compares it with the data the check itself reads.
"""

import re
import tomllib
from importlib import resources
from pathlib import Path

from py_standard.ty_settings import CANONICAL, UNSET

README = Path(__file__).parent.parent / "README.md"


def _section(name: str) -> str:
    match = re.search(
        rf"<!-- sync:{name} -->(.*?)<!-- /sync:{name} -->",
        README.read_text(),
        re.DOTALL,
    )
    assert match, f"README has no sync:{name} section"
    return match.group(1)


def _toml(name: str) -> dict:
    block = re.search(r"```toml\n(.*?)```", _section(name), re.DOTALL)
    assert block, f"sync:{name} has no toml block"
    return tomllib.loads(block.group(1))


def _flatten(table: dict, prefix: str = "") -> dict[str, object]:
    flat: dict[str, object] = {}
    for key, value in table.items():
        if isinstance(value, dict):
            flat.update(_flatten(value, f"{prefix}{key}."))
        else:
            flat[f"{prefix}{key}"] = value
    return flat


def _data(path: str) -> dict:
    raw = resources.files("py_standard").joinpath(path).read_bytes()
    return tomllib.loads(raw.decode())


def test_rule_list_matches_bundled_base():
    assert _toml("rules") == _data("data/ruff-base.toml")


def test_setup_snippet_extends_select_with_exactly_the_base_codes():
    lint = _toml("setup")["tool"]["ruff"]["lint"]
    assert "select" not in lint
    assert (
        lint["extend-select"] == _data("data/ruff-base.toml")["lint"]["extend-select"]
    )


def test_toolchain_matches_bundled_pins():
    assert _toml("toolchain") == _data("data/toolchain.toml")


def test_ty_settings_match_canonical_data():
    wanted = {key: value for key, value in CANONICAL.items() if value is not UNSET}
    assert _flatten(_toml("ty")["tool"]["ty"]) == wanted


def test_ty_unset_keys_match_canonical_data():
    listed = set(re.findall(r"`([^`]+)`", _section("ty-unset")))
    assert listed == {key for key, value in CANONICAL.items() if value is UNSET}
