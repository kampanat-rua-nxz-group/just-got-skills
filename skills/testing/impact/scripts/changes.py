#!/usr/bin/env python3
"""List what a change touches: commits, files and the top-level symbols it adds, changes or deletes.

Usage:
    python3 changes.py [--base <ref>]

Compares the working tree (tracked changes and untracked files) with the merge
base of HEAD and --base (default: origin/main, origin/master, main or master).
For each changed or deleted symbol it counts the other files that name it, so
step 3 of the impact skill starts from the callers, not a search for them.
Symbols are matched by name with regular expressions: TypeScript/JavaScript
declarations and Python def/class. A count is a lead to read, not proof.
Read-only. Exit 0, or 2 when git cannot resolve the base.
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys

DECLARATION = re.compile(
    r"^\s*(?:export\s+)?(?:default\s+)?(?:declare\s+)?(?:abstract\s+)?(?:async\s+)?"
    r"(?:function\*?|class|const|let|var|interface|type|enum|def)\s+([A-Za-z_$][\w$]*)"
)
EXPORTED = re.compile(r"^\s*export\s|^(?:async\s+)?def\s|^class\s")
SOURCE = re.compile(r"\.(ts|tsx|js|jsx|mjs|cjs|py)$")
MAX_CALLERS = 5


class GitError(Exception):
    pass


def git(*args: str, ok: tuple[int, ...] = (0,)) -> str:
    result = subprocess.run(["git", *args], capture_output=True, text=True, check=False)
    if result.returncode not in ok:
        raise GitError(result.stderr.strip() or f"git {' '.join(args)} failed")
    return result.stdout


def resolve_base(named: str | None) -> str:
    candidates = [named] if named else ["origin/main", "origin/master", "main", "master"]
    for ref in candidates:
        if git("rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}", ok=(0, 1)).strip():
            return git("merge-base", ref, "HEAD").strip()
    raise GitError(f"base {named!r} does not resolve" if named else "no main or master branch found")


def declared(lines: list[str]) -> set[str]:
    names = set()
    for line in lines:
        match = DECLARATION.match(line)
        if match and EXPORTED.match(line):
            names.add(match.group(1))
    return names


def file_symbols(base: str) -> list[tuple[str, str, str]]:
    """Return (kind, name, path) for symbols added, changed or deleted against base."""
    found = []
    diff = git("diff", "--unified=0", base, "--", ".")
    for chunk in re.split(r"^diff --git ", diff, flags=re.MULTILINE)[1:]:
        header = re.search(r"^\+\+\+ (?:b/(.+)|/dev/null)$", chunk, re.MULTILINE)
        minus = re.search(r"^--- (?:a/(.+)|/dev/null)$", chunk, re.MULTILINE)
        path = (header and header.group(1)) or (minus and minus.group(1))
        if not path or not SOURCE.search(path):
            continue
        plus = [line[1:] for line in chunk.splitlines() if line.startswith("+") and not line.startswith("+++")]
        gone = [line[1:] for line in chunk.splitlines() if line.startswith("-") and not line.startswith("---")]
        added, removed = declared(plus), declared(gone)
        hunk_names = set()
        for line in chunk.splitlines():
            context = re.match(r"^@@ [^@]+ @@\s*(.*)$", line)
            if context:
                hunk_names |= declared([context.group(1)])
        found += [("added", name, path) for name in sorted(added - removed)]
        found += [("deleted", name, path) for name in sorted(removed - added)]
        found += [("changed", name, path) for name in sorted((added & removed) | (hunk_names - added - removed))]
    untracked = git("ls-files", "--others", "--exclude-standard").splitlines()
    for path in untracked:
        if SOURCE.search(path):
            with open(path, encoding="utf-8", errors="replace") as handle:
                found += [("added", name, path) for name in sorted(declared(handle.read().splitlines()))]
    return found


def callers(name: str, path: str) -> list[str]:
    hits = git("grep", "-l", "-w", "--untracked", "-e", name, "--", ".", f":!{path}", ok=(0, 1))
    return [line for line in hits.splitlines() if line]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--base", help="branch or commit to compare against")
    args = parser.parse_args(argv)
    try:
        base = resolve_base(args.base)
        print(f"Merge base: {base[:12]}")
        print("Commits:")
        print("\n".join(f"  {line}" for line in git("log", "--oneline", f"{base}..HEAD").splitlines()) or "  none")
        print("Files:")
        for line in git("diff", "--name-status", base).splitlines():
            print(f"  {line.replace(chr(9), ' ')}")
        for path in git("ls-files", "--others", "--exclude-standard").splitlines():
            print(f"  ? {path}")
        print("Symbols:")
        symbols = file_symbols(base)
        for kind, name, path in symbols:
            if kind == "added":
                print(f"  added: {name} ({path})")
                continue
            used = callers(name, path)
            shown = ", ".join(used[:MAX_CALLERS]) + (" ..." if len(used) > MAX_CALLERS else "")
            print(f"  {kind}: {name} ({path}) used in {len(used)} files" + (f": {shown}" if used else ""))
        if not symbols:
            print("  none found by name; read the diff")
    except GitError as exc:
        print(f"changes: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
