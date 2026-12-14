"""Commit subject rule: ``type(scope)?: lowercase imperative summary``.

One rule for commits and PR titles in every consumer repo. No trailing period;
optional `` (#N)`` suffixes; scope optional. Subjects git generates (``Merge``,
``Revert``) and autosquash prefixes (``fixup!``, ``squash!``, ``amend!``) pass.
"""

import argparse
import re
import sys
from pathlib import Path

TYPES = ("feat", "fix", "perf", "refactor", "test", "docs", "build", "ci", "chore")

_SUFFIX = re.compile(r"( \(#\d+\))+$")
_SUBJECT = re.compile(rf"({'|'.join(TYPES)})(\([^()\s]+\))?: [a-z0-9`./_-]\S*( \S+)*")
_AUTOSQUASH = ("fixup! ", "squash! ", "amend! ")


def problem(subject: str) -> str | None:
    """Return why ``subject`` is rejected, or None if it passes."""
    if subject.startswith(("Merge ", "Revert ")):
        return None
    for prefix in _AUTOSQUASH:
        if subject.startswith(prefix):
            subject = subject.removeprefix(prefix)
            break
    body = _SUFFIX.sub("", subject)
    if _SUBJECT.fullmatch(body) and not body.endswith(".") and "\n" not in subject:
        return None
    return (
        f"bad subject {subject!r}: use `type(scope): lowercase summary`, "
        "e.g. `fix(cli): handle empty input`; scope optional, "
        "optional ' (#N)' suffix, no trailing period\n"
        f"allowed types: {', '.join(TYPES)}"
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="py-standard-commit-subject")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("subject", nargs="?", help="a commit subject or PR title")
    source.add_argument(
        "--file", type=Path, help="commit message file (commit-msg hook)"
    )
    args = parser.parse_args(argv)

    if args.file:
        lines = args.file.read_text().splitlines()
        subject = next((ln for ln in lines if not ln.startswith("#")), "")
    else:
        subject = args.subject
    message = problem(subject)
    if message:
        print(message, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
