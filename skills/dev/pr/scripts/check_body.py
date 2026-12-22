#!/usr/bin/env python3
"""Check a drafted PR body against the branch diff: scope naming and test run evidence.

Run from the repo root on the branch being drafted. Read-only. Pass the body as a
file or on stdin with `-`, and one --allow per folder listed under "In:" in ## Scope.

  check_body.py --base <ref> --allow <folder> [--allow <folder>] <body file | ->

Prints:

  not named in ## Scope: <file>      one line per changed file outside --allow
  New tests: <n>                     test() lines the branch adds in spec or test files
  Run result: ok | missing | n/a     a line with a count of passed tests
  Repeat-each: ok | missing | not clean | n/a
  Ready: yes | no

Run evidence is asked for only when the branch adds tests and has a Playwright config.

Exit 0 when ready, 1 when not, 2 when the input cannot be read.
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

COMMENT = re.compile(r"<!--.*?-->", re.DOTALL)
SCOPE = re.compile(r"^## Scope[ \t]*$(.*?)(?=^## |\Z)", re.MULTILINE | re.DOTALL)
TEST_FILE = re.compile(r"\.(spec|test)\.[cm]?[jt]sx?$")
NEW_TEST = re.compile(r"^\+\s*test(\.(only|skip|fixme|fail))?\(")
PLAYWRIGHT_CONFIG = re.compile(r"(^|/)playwright[\w.-]*\.config\.[cm]?[jt]s$")
REPEAT = re.compile(r"repeat-each", re.IGNORECASE)
BLOCK_END = re.compile(r"^(- |#)")


class CheckError(Exception):
    pass


def git(*args: str) -> str:
    result = subprocess.run(["git", *args], capture_output=True, text=True, check=False)
    if result.returncode != 0:
        raise CheckError(result.stderr.strip() or f"git {' '.join(args)} failed")
    return result.stdout


def names(scope: str, path: str) -> bool:
    """True when the scope text holds the full path or the bare file name as a whole word."""
    return any(re.search(rf"(?<![\w./-]){re.escape(name)}(?![\w-]|\.\w)", scope)
               for name in (path, path.rsplit("/", 1)[-1]))


def unnamed_files(body: str, changed: list[str], allow: list[str]) -> list[str]:
    match = SCOPE.search(body)
    scope = match.group(1) if match else ""
    folders = tuple(folder.rstrip("/") + "/" for folder in allow)
    return [path for path in changed if not path.startswith(folders) and not names(scope, path)]


def count_new_tests(base: str, changed: list[str]) -> int:
    specs = [path for path in changed if TEST_FILE.search(path)]
    if not specs:
        return 0
    diff = git("diff", f"{base}...HEAD", "--", *specs)
    return sum(1 for line in diff.splitlines() if NEW_TEST.match(line))


def count(word: str, text: str) -> int | None:
    """Sum of `3 passed` and `passed 3` counts, or None when the word has no count."""
    found = re.findall(rf"\b(\d+) {word}\b|\b{word} (\d+)\b", text, re.IGNORECASE)
    return sum(int(before or after) for before, after in found) if found else None


def split_repeat(body: str) -> tuple[str, str]:
    """Return (repeat-each bullets with their nested lines, everything else)."""
    repeat, rest, inside = [], [], False
    for line in body.splitlines():
        if BLOCK_END.match(line):
            inside = False
        inside = inside or bool(REPEAT.search(line))
        (repeat if inside else rest).append(line)
    return "\n".join(repeat), "\n".join(rest)


def repeat_state(text: str) -> str:
    if not count("passed", text):
        return "missing"
    return "not clean" if count("failed", text) or count("flaky", text) else "ok"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("body", help="file with the drafted body, or - for stdin")
    parser.add_argument("--base", required=True, help="base ref the branch is compared with")
    parser.add_argument("--allow", action="append", required=True, metavar="FOLDER",
                        help="folder the branch covers; repeat for each")
    args = parser.parse_args(argv)
    try:
        raw = sys.stdin.read() if args.body == "-" else Path(args.body).read_text(encoding="utf-8")
        changed = git("diff", "--name-only", f"{args.base}...HEAD").splitlines()
        new_tests = count_new_tests(args.base, changed)
        playwright = any(PLAYWRIGHT_CONFIG.search(path)
                         for path in git("ls-tree", "-r", "--name-only", "HEAD").splitlines())
    except (CheckError, OSError) as exc:
        print(f"check_body: {exc}", file=sys.stderr)
        return 2

    body = COMMENT.sub("", raw)
    missing = unnamed_files(body, changed, args.allow)
    run_result = repeat = "n/a"
    if new_tests and playwright:
        repeat_text, rest = split_repeat(body)
        run_result = "ok" if count("passed", rest) else "missing"
        repeat = repeat_state(repeat_text)
    ready = not missing and run_result in ("ok", "n/a") and repeat in ("ok", "n/a")

    for path in missing:
        print(f"not named in ## Scope: {path}")
    print(f"New tests: {new_tests}")
    print(f"Run result: {run_result}")
    print(f"Repeat-each: {repeat}")
    print(f"Ready: {'yes' if ready else 'no'}")
    return 0 if ready else 1


if __name__ == "__main__":
    sys.exit(main())
