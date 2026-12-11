"""Console entry point: run every check against one or more consumer directories."""

import argparse
import sys
from pathlib import Path

from py_standard.checks import CI_CHECKS, LOCAL_ONLY_CHECKS
from py_standard.config import Consumer


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="py-standard-check")
    parser.add_argument("consumers", nargs="*", type=Path, default=[Path()])
    parser.add_argument(
        "--local",
        action="store_true",
        help="also compare the consumer's .venv with uv.lock",
    )
    args = parser.parse_args(argv)

    checks = CI_CHECKS + (LOCAL_ONLY_CHECKS if args.local else [])
    failures: list[str] = []
    for path in args.consumers:
        consumer = Consumer(path)
        messages = [message for check in checks for message in check(consumer)]
        failures.extend(f"{path}: {m}" for m in [*consumer.problems, *messages])
    for line in failures:
        print(line)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
