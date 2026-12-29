#!/usr/bin/env python3
"""List changed files a commit should justify before it is drafted.

Compares the working tree (tracked, untracked and deleted files; ignored files
skipped) with a base commit or tree, then prints one line per finding:

  watch list: <path>             dependency manifest, lockfile, runner config, env file, snapshot
  outside scope: <path>          changed file outside every --allow path
  junk file: <path>              .DS_Store or Thumbs.db, reported inside an allowed path too
  crossed <N> lines: <path> (<before> -> <after>)
  secret/PII?: <path>:<line> (<kind>)    with --secrets; added lines only, value never printed

Binary files (a NUL byte in the old or new version) skip the line and secret checks.

Exit 0 when clean, 1 when there are findings, 2 when git fails.
"""
from __future__ import annotations

import argparse
import difflib
import fnmatch
import re
import subprocess
import sys
from pathlib import Path

WATCH_NAMES = (
    "package.json", "package-lock.json", "npm-shrinkwrap.json", "yarn.lock",
    "pnpm-lock.yaml", "bun.lock", "bun.lockb",
    "playwright.config.*", ".env", ".env.*", "*.snap",
)
WATCH_DIR_SUFFIX = "-snapshots"
JUNK_NAMES = {".DS_Store", "Thumbs.db"}
SECRET_PATTERNS = (
    ("private key block", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("cloud access key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("platform token", re.compile(r"\b(?:ghp|gho|ghs|xox[bap])[_-][A-Za-z0-9-]{16,}")),
    ("key assignment", re.compile(
        r"(?i)(api[_-]?key|secret|token|passw(or)?d|private[_-]?key|mnemonic)\w*[\"']?\s*[:=]\s*[\"'][^\"'\s]{6,}")),
    ("long digit run", re.compile(r"(?<!\d)\d{13,19}(?!\d)")),
)


class GitError(Exception):
    pass


def git(*args: str, data: str | None = None) -> str:
    result = subprocess.run(
        ["git", *args], input=data, capture_output=True, text=True, check=False,
    )
    if result.returncode != 0:
        raise GitError(result.stderr.strip() or f"git {' '.join(args)} failed")
    return result.stdout


def blob(sha: str) -> bytes:
    result = subprocess.run(["git", "cat-file", "blob", sha], capture_output=True, check=False)
    if result.returncode != 0:
        raise GitError(result.stderr.decode(errors="replace").strip() or f"git cat-file {sha} failed")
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


def added_lines(before: str, after: str) -> list[tuple[int, str]]:
    """Return (line number, text) for lines in after that are not in before."""
    old, new = before.splitlines(), after.splitlines()
    added = []
    for tag, _i1, _i2, j1, j2 in difflib.SequenceMatcher(None, old, new, autojunk=False).get_opcodes():
        if tag in ("insert", "replace"):
            added += [(number + 1, new[number]) for number in range(j1, j2)]
    return added


def secret_hits(path: str, before: str, after: str) -> list[str]:
    hits = []
    for number, text in added_lines(before, after):
        for kind, pattern in SECRET_PATTERNS:
            if pattern.search(text):
                hits.append(f"secret/PII?: {path}:{number} ({kind})")
                break
    return hits


def findings(base_ref: str, allowed: list[str], limit: int, secrets: bool = False) -> tuple[int, list[str]]:
    base = base_blobs(base_ref)
    changed = changed_files(base)
    report: list[str] = []
    for path, deleted in changed:
        suffix = " (deleted)" if deleted else ""
        if not deleted and Path(path).name in JUNK_NAMES:
            report.append(f"junk file: {path}")
        elif on_watch_list(path):
            report.append(f"watch list: {path}{suffix}")
        elif allowed and not in_allowed(path, allowed):
            report.append(f"outside scope: {path}{suffix}")
        if deleted:
            continue
        old = blob(base[path]) if path in base else b""
        new = Path(path).read_bytes()
        if b"\0" in old or b"\0" in new:
            continue
        before_text = old.decode("utf-8", errors="replace")
        after_text = new.decode("utf-8", errors="replace")
        before, after = line_count(before_text), line_count(after_text)
        if before <= limit < after:
            report.append(f"crossed {limit} lines: {path} ({before} -> {after})")
        if secrets:
            report += secret_hits(path, before_text, after_text)
    return len(changed), report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--base", default="HEAD", help="commit or tree to compare against (default HEAD)")
    parser.add_argument("--allow", action="append", default=[], metavar="PATH",
                        help="folder, file or glob in scope; repeat for each; omit to check only the watch list")
    parser.add_argument("--limit", type=int, default=1000, help="line count a file must not cross (default 1000)")
    parser.add_argument("--secrets", action="store_true",
                        help="also flag added lines that look like a secret or personal data")
    args = parser.parse_args(argv)
    try:
        count, report = findings(args.base, args.allow, args.limit, args.secrets)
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
