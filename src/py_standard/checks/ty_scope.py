"""ty must run over the whole repo: a ``ty check`` command exists and names no path.

The check reads tracked shell scripts, git hooks and workflow files line by line
with ``shlex``. It is not a shell or YAML parser; README "What the check verifies"
lists what it does not see.
"""

import os
import re
import shlex
import subprocess
from collections.abc import Iterator
from pathlib import Path, PurePosixPath

from py_standard.config import SKIPPED_DIRS, Consumer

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
_VARIABLES = re.compile(r"(?:\$(?:\{[^}]*\}|\w+|[@*#?!$-])?)+")
_PREFIXES = {"if", "then", "else", "elif", "do", "while", "until", "!", "{", "time"}
_PRINTERS = {"echo", "printf"}
_OPERATORS = set("();<>|&")
# Workflow lines that run nothing: YAML comments and step names.
_YAML_LABEL = re.compile(r"\s*(?:-\s+)?(?:#|name:)")
_RUN_KEY = re.compile(r"^\s*(?:-\s+)?run:\s*")
_QUOTED = re.compile(r"""^(['"])(.*)\1\s*(?:#.*)?$""")
_EXPRESSION = re.compile(r"\$\{\{.*?\}\}")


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


def _source(root: Path, name: str) -> tuple[str, bool] | None:
    """``(text, is a workflow)`` for a file the check reads, else ``None``."""
    path, file = PurePosixPath(name), root / name
    workflow = _is_workflow(path)
    if not (workflow or path.suffix in _SHELL_SUFFIXES or not path.suffix):
        return None
    if not file.is_file():
        return None
    content = file.read_bytes()
    if not (workflow or _is_shell(path, content)):
        return None
    return content.decode(errors="replace").replace("\r\n", "\n"), workflow


def _logical_lines(text: str) -> Iterator[tuple[int, str]]:
    """Lines with backslash continuations joined, numbered where each one starts."""
    start, joined = 1, ""
    for number, line in enumerate(text.split("\n"), 1):
        start = start if joined else number
        continued = (len(line) - len(line.rstrip("\\"))) % 2
        if continued and not line.lstrip().startswith("#"):
            joined += line[:-1]
            continue
        yield start, joined + line
        joined = ""
    if joined:
        yield start, joined


def _from_workflow(line: str) -> str:
    """The shell text on a workflow line, without its ``run:`` key and YAML quotes."""
    if _YAML_LABEL.match(line):
        return ""
    line = _EXPRESSION.sub("$EXPRESSION", line)
    line, is_run = _RUN_KEY.subn("", line)
    quoted = _QUOTED.match(line) if is_run else None
    return quoted[2] if quoted else line


def _lex(line: str) -> list[str]:
    lexer = shlex.shlex(line, posix=True, punctuation_chars=True)
    lexer.whitespace_split = True
    return list(lexer)


def _tokens(line: str) -> list[str]:
    # shlex would start a comment at the ``#`` in ``${#x}``; a shell does not.
    line = re.sub(r"(?<=\S)#", "_", line).replace("`", ";")
    try:
        return _lex(line)
    except ValueError:  # e.g. a quote that spans lines: read the words without quotes
        return _lex(re.sub(r"""["'\\]""", " ", line))


def _commands(line: str) -> Iterator[list[str]]:
    """The line's words, split into commands at shell operators."""
    words: list[str] = []
    for token in _tokens(line):
        if not token or not set(token) <= _OPERATORS:
            words.append(token)
            continue
        if set(token) & {"<", ">"} and words and words[-1].isdigit():
            words.pop()  # the file descriptor in ``2>``
        yield words
        words = []
    yield words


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


def _ty_check(words: list[str]) -> list[str] | None:
    """The paths named, if the command runs ``ty check``."""
    start = 0
    while start < len(words) and (words[start] in _PREFIXES or "=" in words[start]):
        start += 1
    if start == len(words) or words[start] in _PRINTERS:
        return None
    for index in range(start, len(words) - 1):
        program = words[index].rsplit("/", 1)[-1].partition("@")[0]
        if program == "ty" and words[index + 1] == "check":
            return _paths(words[index + 2 :])
    return None


def _file_commands(root: Path, name: str) -> Iterator[tuple[int, list[str]]]:
    source = _source(root, name)
    if source is None:
        return
    text, workflow = source
    for number, line in _logical_lines(text):
        for words in _commands(_from_workflow(line) if workflow else line):
            yield number, words


def run(consumer: Consumer) -> list[str]:
    found = False
    messages: list[str] = []
    for name in _tracked(consumer.path):
        for line, words in _file_commands(consumer.path, name):
            paths = _ty_check(words)
            if paths is None:
                continue
            found = True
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
