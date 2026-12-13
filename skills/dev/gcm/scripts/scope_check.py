#!/usr/bin/env python3
"""List changed files a commit should justify before it is drafted.

Compares the working tree (tracked, untracked and deleted files; ignored files
skipped) with a base commit or tree, then prints one line per finding:

  watch list: <path>             dependency manifest, lockfile, runner config, env file, snapshot
  outside scope: <path>          changed file outside every --allow path
  crossed <N> lines: <path> (<before> -> <after>)

Exit 0 when clean, 1 when there are findings, 2 when git fails.
"""
from __future__ import annotations

import argparse
import fnmatch
import subprocess
import sys
from pathlib import Path

WATCH_NAMES = (
    "package.json", "package-lock.json", "npm-shrinkwrap.json", "yarn.lock",
    "pnpm-lock.yaml", "bun.lock", "bun.lockb",
    "playwright.config.*", ".env", ".env.*", "*.snap",
)
WATCH_DIR_SUFFIX = "-snapshots"


class GitError(Exception):
    pass


def git(*args: str, data: str | None = None) -> str:
    result = subprocess.run(
        ["git", *args], input=data, capture_output=True, text=True, check=False,
    )
    if result.returncode != 0:
        raise GitError(result.stderr.strip() or f"git {' '.join(args)} failed")
    return result.stdout


def split_z(output: str) -> list[str]:
    return [item for item in output.split("\0") if item]


def base_blobs(base: str) -> dict[str, str]:
    git("rev-parse", "--verify", "--quiet", f"{base}^{{tree}}")
    blobs: dict[str, str] = {}
    for entry in split_z(git("ls-tree", "-r", "-z", base)):
        meta, path = entry.split("\t", 1)
        mode, kind, sha = meta.split()
        if kind == "blob":
            blobs[path] = sha
    return blobs


def working_files() -> list[str]:
    names = set(split_z(git("ls-files", "-z", "--cached")))
    names.update(split_z(git("ls-files", "-z", "--others", "--exclude-standard")))
    return sorted(name for name in names if Path(name).is_file())


def changed_files(base: dict[str, str]) -> list[tuple[str, bool]]:
    """Return (path, deleted) for every path that differs from the base."""
    present = working_files()
    hashes = git("hash-object", "--stdin-paths", data="\n".join(present) + "\n").split() if present else []
    current = dict(zip(present, hashes))
    changed = [(path, False) for path, sha in current.items() if base.get(path) != sha]
    changed += [(path, True) for path in base if path not in current]
    return sorted(changed)


def line_count(text: str) -> int:
    return len(text.splitlines())


def in_allowed(path: str, allowed: list[str]) -> bool:
    for entry in allowed:
        prefix = entry.rstrip("/")
        if path == prefix or path.startswith(prefix + "/") or fnmatch.fnmatch(path, entry):
            return True
    return False


def on_watch_list(path: str) -> bool:
    parts = Path(path).parts
    if any(part.endswith(WATCH_DIR_SUFFIX) for part in parts[:-1]):
        return True
    return any(fnmatch.fnmatch(parts[-1], pattern) for pattern in WATCH_NAMES)


def findings(base_ref: str, allowed: list[str], limit: int) -> tuple[int, list[str]]:
    base = base_blobs(base_ref)
    changed = changed_files(base)
    report: list[str] = []
    for path, deleted in changed:
        suffix = " (deleted)" if deleted else ""
        if on_watch_list(path):
            report.append(f"watch list: {path}{suffix}")
        elif allowed and not in_allowed(path, allowed):
            report.append(f"outside scope: {path}{suffix}")
        if deleted:
            continue
        before = line_count(git("cat-file", "blob", base[path])) if path in base else 0
        after = line_count(Path(path).read_text(encoding="utf-8", errors="replace"))
        if before <= limit < after:
            report.append(f"crossed {limit} lines: {path} ({before} -> {after})")
    return len(changed), report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--base", default="HEAD", help="commit or tree to compare against (default HEAD)")
    parser.add_argument("--allow", action="append", default=[], metavar="PATH",
                        help="folder, file or glob in scope; repeat for each; omit to check only the watch list")
    parser.add_argument("--limit", type=int, default=1000, help="line count a file must not cross (default 1000)")
    args = parser.parse_args(argv)
    try:
        count, report = findings(args.base, args.allow, args.limit)
    except GitError as exc:
        print(f"scope check: cannot read base {args.base!r}: {exc}", file=sys.stderr)
        return 2
    print(f"scope check against {args.base}: {count} changed files")
    if not report:
        print("clean")
        return 0
    print("\n".join(report))
    return 1


if __name__ == "__main__":
    sys.exit(main())
