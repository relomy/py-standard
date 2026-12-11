"""Local mode only: the consumer's ``.venv`` must match ``uv.lock`` for ruff, ty, xenon.

Installed versions are read from the ``*.dist-info`` directories under the venv's
``site-packages``, so no interpreter in the venv is ever executed.
"""

from pathlib import Path

from py_standard.config import Consumer, normalize, toolchain

_HINT = "run `uv sync`"


def _installed(venv: Path) -> dict[str, str]:
    found: dict[str, str] = {}
    for info in venv.glob("**/site-packages/*.dist-info"):
        name, _, version = info.name.removesuffix(".dist-info").partition("-")
        found[normalize(name)] = version
    return found


def _locked(lock: dict) -> dict[str, str]:
    packages = lock.get("package", [])
    return {normalize(p["name"]): p["version"] for p in packages if "version" in p}


def run(consumer: Consumer) -> list[str]:
    venv = consumer.path / ".venv"
    if not venv.is_dir():
        return [f".venv is missing: {_HINT} to create it"]
    lock = consumer.lock
    if lock is None:
        return []  # a missing or malformed lock is reported once by the consumer
    installed, locked = _installed(venv), _locked(lock)
    messages = []
    for tool in toolchain():
        wanted = locked.get(tool)
        if wanted is None:
            continue  # absence from the lock is reported by the pin check
        have = installed.get(tool)
        if have is None:
            messages.append(
                f".venv: {tool} not installed, uv.lock has {wanted}: {_HINT}"
            )
        elif have != wanted:
            messages.append(
                f".venv: {tool} installed {have}, uv.lock has {wanted}: {_HINT}"
            )
    return messages
