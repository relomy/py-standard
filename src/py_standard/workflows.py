"""The shell scripts in the ``run:`` steps of a GitHub workflow or composite action.

The standard library has no YAML parser, so this reads the text: every ``run:`` key
and the more deeply indented lines that belong to it, as a block or folded scalar.
"""

import re
import textwrap
from itertools import pairwise

_RUN = re.compile(r"^(\s*(?:-\s+)?)run:(?:\s+(.*))?$")
_BLOCK = re.compile(r"^([|>])[-+0-9]*\s*(?:#.*)?$")
_QUOTED = re.compile(r"""^(?:'((?:[^']|'')*)'|"((?:[^"\\]|\\.)*)")""")
_EXPRESSION = re.compile(r"\$\{\{.*?\}\}")


def _continuation(lines: list[str], start: int, column: int) -> list[str]:
    """The lines from ``start`` that are blank or indented past ``column``."""
    end = start
    while end < len(lines) and (
        not lines[end].strip() or len(lines[end]) - len(lines[end].lstrip()) > column
    ):
        end += 1
    return lines[start:end]


def _folded(lines: list[str]) -> str:
    """Join lines as YAML folds them: a blank line still breaks the line."""
    text = lines[0]
    for previous, current in pairwise(lines):
        text += ("\r" if previous.strip() and current.strip() else "\n") + current
    return text


def _unquote(scalar: str) -> str:
    match = _QUOTED.match(scalar)
    if match is None:
        return scalar
    single, double = match.groups()
    if single is not None:
        return single.replace("''", "'")
    return re.sub(r"\\(.)", r"\1", double)


def _script(value: str, body: list[str], index: int) -> tuple[int, str]:
    """The script of the ``run:`` key on line ``index`` and its first line number."""
    block = _BLOCK.match(value)
    if block is None:
        return index + 1, _unquote(_folded([value, *(line.strip() for line in body)]))
    dedented = textwrap.dedent("\n".join(body)).split("\n")
    text = "\n".join(dedented) if block[1] == "|" or not body else _folded(dedented)
    return index + 2, text


def run_scripts(text: str) -> list[tuple[int, str]]:
    """``(line number, script)`` for each ``run:`` step, expressions masked."""
    lines = text.split("\n")
    found: list[tuple[int, str]] = []
    index = 0
    while index < len(lines):
        match = _RUN.match(lines[index])
        if match is None:
            index += 1
            continue
        body = _continuation(lines, index + 1, len(match[1]))
        line, script = _script((match[2] or "").strip(), body, index)
        found.append((line, _EXPRESSION.sub("$GITHUB_EXPRESSION", script)))
        index += 1 + len(body)
    return found
