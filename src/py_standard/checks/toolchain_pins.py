"""The consumer's ruff, ty and xenon pins must match the tag's tested toolchain.

The specifier in ``pyproject.toml`` may be any that admits the tested version, while
``uv.lock`` must lock exactly that version, so a loose specifier that locks a
different version is caught.
"""

import re

from py_standard.config import Consumer, normalize, toolchain

_CLAUSE = re.compile(r"^(==|!=|~=|>=|<=|>|<)\s*([0-9][0-9A-Za-z.]*)$")
_REQUIREMENT = re.compile(
    r"^\s*([A-Za-z0-9][A-Za-z0-9._-]*)\s*(?:\[[^\]]*\])?\s*([^;@]*)"
)


def _release(version: str) -> tuple[int, ...]:
    return tuple(int(part) for part in re.findall(r"\d+", version))


def _pad(release: tuple[int, ...], length: int) -> tuple[int, ...]:
    return release + (0,) * (length - len(release))


def _satisfies(version: str, specifier: str) -> bool:
    """Whether ``version`` is allowed by a PEP 440 specifier (release segments only)."""
    have = _release(version)
    for clause in filter(None, (c.strip() for c in specifier.split(","))):
        match = _CLAUSE.match(clause)
        if match is None:
            return False
        op, wanted_text = match.groups()
        wanted = _release(wanted_text)
        size = max(len(have), len(wanted))
        a, b = _pad(have, size), _pad(wanted, size)
        if op == "~=":
            # Compatible release: ``~=1.2.3`` means ``>=1.2.3, <1.3``. Drop the last
            # segment of ``wanted`` and bump the one before it to get the exclusive
            # upper bound. A single-segment ``~=1`` is invalid in PEP 440, so
            # its bound is ``wanted`` itself and nothing satisfies it.
            prefix = wanted[:-1]
            upper = prefix[:-1] + (prefix[-1] + 1,) if len(wanted) > 1 else wanted
            ok = a >= b and _pad(have, len(upper)) < upper
        else:
            ok = {
                "==": a == b,
                "!=": a != b,
                ">=": a >= b,
                "<=": a <= b,
                ">": a > b,
                "<": a < b,
            }[op]
        if not ok:
            return False
    return True


def _requirements(pyproject: dict) -> list[str]:
    project = pyproject.get("project", {})
    found: list[str] = list(project.get("dependencies", []))
    for group in project.get("optional-dependencies", {}).values():
        found.extend(group)
    for group in pyproject.get("dependency-groups", {}).values():
        found.extend(item for item in group if isinstance(item, str))
    return found


def _spec_messages(consumer: Consumer, tools: dict[str, str]) -> list[str]:
    pyproject = consumer.pyproject
    if pyproject is None:
        if (consumer.path / "pyproject.toml").is_file():
            return []  # malformed: reported once by the consumer
        return ["pyproject.toml is missing: cannot check tool pins"]
    specifiers: dict[str, list[str]] = {}
    for requirement in _requirements(pyproject):
        match = _REQUIREMENT.match(requirement)
        if match:
            specifiers.setdefault(normalize(match.group(1)), []).append(
                match.group(2).strip()
            )
    messages = []
    for tool, expected in tools.items():
        found = specifiers.get(tool)
        if found is None:
            messages.append(f"{tool} (spec): not found, expected =={expected}")
        elif not all(_satisfies(expected, spec) for spec in found):
            shown = " ".join(f"{tool}{spec}" for spec in found)
            messages.append(f"{tool} (spec): found {shown}, expected =={expected}")
    return messages


def _lock_messages(consumer: Consumer, tools: dict[str, str]) -> list[str]:
    lock = consumer.lock
    if lock is None:
        return []  # a missing or malformed lock is reported once by the consumer
    locked = {
        normalize(package["name"]): package.get("version")
        for package in lock.get("package", [])
    }
    messages = []
    for tool, expected in tools.items():
        found = locked.get(tool)
        if found is None:
            messages.append(f"{tool} (lock): not found, expected {expected}")
        elif found != expected:
            messages.append(f"{tool} (lock): found {found}, expected {expected}")
    return messages


def run(consumer: Consumer) -> list[str]:
    tools = toolchain()
    return _spec_messages(consumer, tools) + _lock_messages(consumer, tools)
