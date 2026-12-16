#!/usr/bin/env python3
"""Check a commit message against the commitlint config-conventional rules gcm enforces.

Usage:
    python3 check_message.py "<header>" "<body paragraph>" ...   # one argument per -m
    printf '%s\\n' "<whole message>" | python3 check_message.py

Arguments join the way repeated `git commit -m` flags do: one blank line between
paragraphs. Prints `ok` and exits 0, or one `error:` line per broken rule and exits 1.
"""
from __future__ import annotations

import re
import sys

TYPES = ("build", "chore", "ci", "docs", "feat", "fix", "perf", "refactor", "revert", "style", "test")
HEADER = re.compile(r"^(?P<type>[A-Za-z]+)(\([^()]+\))?!?: (?P<subject>.+)$")
MAX_LINE = 100


def errors(message: str) -> list[str]:
    lines = message.rstrip("\n").split("\n")
    problems = []
    match = HEADER.match(lines[0])
    if not match:
        problems.append("header is not 'type(scope): subject'")
    else:
        kind, subject = match.group("type"), match.group("subject").strip()
        if kind not in TYPES:
            problems.append(f"type '{kind}' is not one of {', '.join(TYPES)}")
        if subject[:1].isupper():
            problems.append("subject starts with an uppercase letter")
        if subject.endswith("."):
            problems.append("subject ends with a period")
    if len(lines) > 1 and lines[1].strip():
        problems.append("line 2 must be blank (blank line between header and body)")
    for number, line in enumerate(lines, 1):
        if len(line) > MAX_LINE:
            problems.append(f"line {number} is {len(line)} characters (max {MAX_LINE})")
    return problems


def main(argv: list[str]) -> int:
    message = "\n\n".join(argv) if argv else sys.stdin.read()
    if not message.strip():
        print("error: empty message")
        return 1
    problems = errors(message)
    for problem in problems:
        print(f"error: {problem}")
    if problems:
        return 1
    print("ok")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
