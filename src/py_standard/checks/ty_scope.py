"""ty must run over the whole repo: a ``ty check`` command exists and names no path.

The check reads the tracked shell scripts, git hooks and workflow ``run:`` steps as
text. It does not see a path hidden in a variable, or a command built by another
program (a Makefile, a Python script, a quoted ``bash -c`` string).
"""

import os
import re
import subprocess
from pathlib import Path, PurePosixPath

from py_standard.config import SKIPPED_DIRS, Consumer
from py_standard.shell import Word, commands
from py_standard.workflows import run_scripts

_SHELL_SUFFIXES = {".sh", ".bash", ".zsh"}
_HOOK_DIRS = {".githooks", ".husky"}
_SHELL_SHEBANG = re.compile(rb"^#!.*\b(?:sh|bash|zsh|dash|ksh)\b")
# ``ty check`` options that take their value as the next word, from
# ``ty check --help`` for the pinned ty, plus its hidden aliases.
_VALUE_OPTIONS = frozenset(
    {
        "--baseline",
        "--color",
        "--config",
        "--config-file",
        "--error",
        "--exclude",
        "--extra-search-path",
        "--ignore",
        "--output-format",
        "--platform",
        "--project",
        "--python",
        "--python-platform",
        "--python-version",
        "--target-version",
        "--typeshed",
        "--custom-typeshed-dir",
        "--venv",
        "--warn",
    }
)
_VARIABLES = re.compile(r"(?:\$(?:\{[^}]*\}|\w+|[@*#?!$-]|\(\)))+")
_PREFIXES = {"if", "then", "else", "elif", "do", "while", "until", "!", "{", "time"}
_PRINTERS = {"echo", "printf"}


def _tracked(root: Path) -> list[str]:
    """Tracked files under ``root``; every file there when it is not a git work tree."""
    try:
        proc = subprocess.run(
            ["git", "ls-files", "-z"],
            cwd=root,
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError:
        proc = None
    if proc is not None and proc.returncode == 0:
        return sorted(name for name in proc.stdout.split("\0") if name)
    found: list[str] = []
    for current, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in SKIPPED_DIRS]
        found.extend(Path(current, f).relative_to(root).as_posix() for f in files)
    return sorted(found)


def _is_workflow(path: PurePosixPath) -> bool:
    if path.parts[:2] == (".github", "workflows"):
        return path.suffix in {".yml", ".yaml"}
    return path.parts[:2] == (".github", "actions") and path.name in {
        "action.yml",
        "action.yaml",
    }


def _is_shell(path: PurePosixPath, content: bytes) -> bool:
    if path.suffix in _SHELL_SUFFIXES:
        return True
    if path.suffix:
        return False
    if content.startswith(b"#!"):
        return _SHELL_SHEBANG.match(content) is not None
    return path.parts[0] in _HOOK_DIRS


def _scripts(root: Path, name: str) -> list[tuple[int, str]]:
    """``(first line, shell text)`` for everything in the file that a shell runs."""
    path, file = PurePosixPath(name), root / name
    workflow = _is_workflow(path)
    if not (workflow or path.suffix in _SHELL_SUFFIXES or not path.suffix):
        return []
    if not file.is_file():
        return []
    content = file.read_bytes()
    text = content.decode(errors="replace").replace("\r\n", "\n")
    if workflow:
        return run_scripts(text)
    return [(1, text)] if _is_shell(path, content) else []


def _paths(args: list[str]) -> list[str] | None:
    """The path arguments of ``ty check``; ``None`` if it only asks for help."""
    paths: list[str] = []
    remaining = iter(args)
    for arg in remaining:
        if arg in ("-h", "--help"):
            return None
        if arg == "--":
            paths.extend(remaining)
        elif arg.startswith("--"):
            if arg in _VALUE_OPTIONS:
                next(remaining, None)
        elif arg.startswith("-") and len(arg) > 1:
            if arg.find("c") == len(arg) - 1:  # ``-c``, ``-vc``: value comes next
                next(remaining, None)
        elif arg and not _VARIABLES.fullmatch(arg):
            paths.append(arg)
    return paths


def _ty_check(command: list[Word]) -> tuple[int, list[str]] | None:
    """``(line, paths)`` if the command runs ``ty check``."""
    words = [word.text for word in command]
    start = 0
    while start < len(words) and (words[start] in _PREFIXES or "=" in words[start]):
        start += 1
    if start == len(words) or words[start] in _PRINTERS:
        return None
    for index in range(start, len(words) - 1):
        program = words[index].rsplit("/", 1)[-1].partition("@")[0]
        if program == "ty" and words[index + 1] == "check":
            paths = _paths(words[index + 2 :])
            return None if paths is None else (command[index].line, paths)
    return None


def run(consumer: Consumer) -> list[str]:
    found = False
    messages: list[str] = []
    for name in _tracked(consumer.path):
        for first_line, script in _scripts(consumer.path, name):
            for command in commands(script, first_line):
                ty = _ty_check(command)
                if ty is None:
                    continue
                found = True
                line, paths = ty
                if paths:
                    messages.append(
                        f"{name}:{line}: `ty check` names a path ({' '.join(paths)}), "
                        "so ty does not cover the whole repo; drop the path"
                    )
    if not found:
        messages.append(
            "no `ty check` command found in tracked shell scripts, git hooks or "
            "workflow files, so nothing shows that ty runs; add `uv run ty check`"
        )
    return messages
