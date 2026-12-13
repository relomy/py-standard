"""This repo's own dev group must pin exactly the tested toolchain."""

import tomllib
from pathlib import Path

from conftest import REPO, TOOLCHAIN


def test_dev_group_pins_match_toolchain():
    pyproject = tomllib.loads((Path(REPO) / "pyproject.toml").read_text())
    pinned = {}
    for spec in pyproject["dependency-groups"]["dev"]:
        name, sep, version = spec.partition("==")
        if sep and name in TOOLCHAIN:
            pinned[name] = version
    assert pinned == TOOLCHAIN, "pyproject dev group and toolchain.toml disagree"
