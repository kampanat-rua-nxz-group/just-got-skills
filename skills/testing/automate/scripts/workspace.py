#!/usr/bin/env python3
"""Start and Finish facts for an automate playbook, in one call each.

  python3 workspace.py start
      Branch, working-tree state, Playwright config and testDir, test scripts
      from package.json, and `Base: <tree>`, a snapshot of the working tree.
  python3 workspace.py finish --base <tree> --allow <path> [--allow <path> ...]
      `Head: <tree>`, the diff stat from base to head, and one
      `outside scope: <path>` line per changed file outside every --allow path.

A snapshot is a tree hash of tracked and untracked files (ignored files skipped).
It writes objects only: no refs, no change to the real index.
Exit 0 when clean, 1 when finish finds files outside scope, 2 when git fails.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

TEST_SCRIPT = re.compile(r"test|e2e|playwright|spec", re.IGNORECASE)


class GitError(Exception):
    pass


def git(*args: str, env: dict | None = None, data: str | None = None) -> str:
    result = subprocess.run(["git", *args], capture_output=True, text=True,
                            check=False, env=env, input=data)
    if result.returncode != 0:
        raise GitError(result.stderr.strip() or f"git {' '.join(args)} failed")
    return result.stdout


def snapshot() -> str:
    root = git("rev-parse", "--show-toplevel").strip()
    with tempfile.TemporaryDirectory() as directory:
        env = {**os.environ, "GIT_INDEX_FILE": str(Path(directory) / "index")}
        has_head = subprocess.run(["git", "rev-parse", "--verify", "--quiet", "HEAD"],
                                  capture_output=True, check=False).returncode == 0
        if has_head:
            git("-C", root, "read-tree", "HEAD", env=env)
        changed = git("-C", root, "diff", "-z", "--name-only", "HEAD") if has_head else ""
        untracked = git("-C", root, "ls-files", "-z", "-o", "--exclude-standard")
        paths = changed + untracked
        if paths:
            git("-C", root, "update-index", "-z", "--add", "--remove", "--stdin", env=env, data=paths)
        return git("-C", root, "write-tree", env=env).strip()


def playwright_config() -> str:
    for path in sorted(Path(".").glob("playwright.config.*")):
        match = re.search(r"testDir\s*:\s*['\"]([^'\"]+)", path.read_text(encoding="utf-8"))
        return f"{path} (testDir {match.group(1)})" if match else str(path)
    return "none at repo root"


def test_scripts() -> list[str]:
    path = Path("package.json")
    if not path.is_file():
        return []
    try:
        scripts = json.loads(path.read_text(encoding="utf-8")).get("scripts", {})
    except json.JSONDecodeError:
        return ["package.json is not valid JSON"]
    return [f"{key} = {value}" for key, value in scripts.items() if TEST_SCRIPT.search(f"{key} {value}")]


def start() -> int:
    branch = git("rev-parse", "--abbrev-ref", "HEAD").strip()
    status = git("status", "--short").rstrip("\n").splitlines()
    print(f"Branch: {branch}")
    print("Working tree: clean" if not status else f"Working tree: {len(status)} changed")
    for line in status:
        print(f"  {line}")
    print(f"Playwright config: {playwright_config()}")
    scripts = test_scripts()
    print("Test scripts:" if scripts else "Test scripts: none in package.json")
    for line in scripts:
        print(f"  {line}")
    print(f"Base: {snapshot()}")
    return 0


def in_allowed(path: str, allowed: list[str]) -> bool:
    return any(path == entry.rstrip("/") or path.startswith(entry.rstrip("/") + "/") for entry in allowed)


def finish(base: str, allowed: list[str]) -> int:
    head = snapshot()
    print(f"Head: {head}")
    print(git("diff", "--stat", base, head).rstrip() or "no changes")
    changed = git("diff", "--name-only", base, head).splitlines()
    outside = [path for path in changed if not in_allowed(path, allowed)]
    for path in outside:
        print(f"outside scope: {path}")
    if not outside:
        print("scope: clean")
    return 1 if outside else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="mode", required=True)
    sub.add_parser("start")
    done = sub.add_parser("finish")
    done.add_argument("--base", required=True, help="tree printed by start")
    done.add_argument("--allow", action="append", default=[], metavar="PATH",
                      help="spec, support or schema folder in scope; repeat for each")
    args = parser.parse_args(argv)
    try:
        return start() if args.mode == "start" else finish(args.base, args.allow)
    except GitError as exc:
        print(f"workspace: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
