"""The documented consumer snippet enables Ruff's defaults plus the base families.

Ruff's default rule set is whatever the pinned Ruff says it is, so this test asks the
pinned Ruff (`ruff check --show-settings`) instead of listing defaults itself.
"""

import re
import subprocess
from pathlib import Path

REPO = Path(__file__).parent.parent
README = REPO / "README.md"
BASE = ["E4", "E7", "E9", "F", "I", "C90", "UP", "B"]


def enabled_rules(project: Path, config: str | None) -> set[str]:
    """Rule codes Ruff enables for a directory holding `config` as pyproject.toml."""
    project.mkdir()
    (project / "a.py").write_text("x = 1\n")
    if config is not None:
        (project / "pyproject.toml").write_text(config)
    proc = subprocess.run(
        ["uv", "run", "--project", str(REPO), "ruff", "check", "--no-cache"]
        + ["--show-settings", "a.py"],
        cwd=project,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    block = re.search(r"linter\.rules\.enabled = \[(.*?)\n\]", proc.stdout, re.DOTALL)
    assert block, "no enabled rule list in --show-settings output"
    return set(re.findall(r"\(([A-Z]+\d+)\)", block.group(1)))


def documented_snippet() -> str:
    section = re.search(
        r"<!-- sync:setup -->(.*?)<!-- /sync:setup -->", README.read_text(), re.DOTALL
    )
    assert section, "README has no sync:setup section"
    block = re.search(r"```toml\n(.*?)```", section.group(1), re.DOTALL)
    assert block, "sync:setup has no toml block"
    return block.group(1)


def test_snippet_enables_ruff_defaults_plus_every_base_rule(tmp_path):
    defaults = enabled_rules(tmp_path / "defaults", None)
    families = enabled_rules(
        tmp_path / "families",
        f"[tool.ruff.lint]\nselect = {BASE!r}\n".replace("'", '"'),
    )
    snippet = enabled_rules(tmp_path / "snippet", documented_snippet())
    assert defaults and families
    assert snippet >= defaults
    assert snippet >= families
    assert snippet == defaults | families
