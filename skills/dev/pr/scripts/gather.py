#!/usr/bin/env python3
"""Gather the facts a PR draft needs: base branch, behind check, template, test commands.

Run from the repo root on the branch being drafted. Read-only apart from
`git fetch`, which --no-fetch skips. Prints:

  Head: <branch>
  Base: <ref> (<named | stacked on PR #n | stacked on a pushed branch with no PR | default>)
  Behind base: 0 | <n> commits, conflicts: none|<files>|not checked (<why>), shared files: none|<files>
  Template: .github/PULL_REQUEST_TEMPLATE.md | none
  Commands: one line per package.json script and CI `run:` command

Exit 0 on success, 2 when git cannot resolve the base.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

SCRIPT_KEYS = re.compile(r"test|lint|type|tsc|check|e2e|format|prettier|build", re.IGNORECASE)
TEMPLATES = (".github/PULL_REQUEST_TEMPLATE.md", ".github/pull_request_template.md")


class GitError(Exception):
    pass


def git(*args: str, ok: tuple[int, ...] = (0,)) -> subprocess.CompletedProcess:
    result = subprocess.run(["git", *args], capture_output=True, text=True, check=False)
    if result.returncode not in ok:
        raise GitError(result.stderr.strip() or f"git {' '.join(args)} failed")
    return result


def out(*args: str) -> str:
    return git(*args).stdout.strip()


def resolves(ref: str) -> bool:
    return git("rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}", ok=(0, 1)).returncode == 0


def is_ancestor(ancestor: str, ref: str) -> bool:
    return git("merge-base", "--is-ancestor", ancestor, ref, ok=(0, 1)).returncode == 0


def distance(oid: str) -> int:
    return int(out("rev-list", "--count", f"{oid}..HEAD"))


def default_base() -> str:
    for ref in ("origin/main", "origin/master", "main", "master"):
        if resolves(ref):
            return ref
    raise GitError("no main or master branch found")


def pr_parent(head: str) -> tuple[str, str] | None:
    """Nearest open PR whose head commit is an ancestor of HEAD."""
    if not shutil.which("gh"):
        return None
    result = subprocess.run(
        ["gh", "pr", "list", "--state", "open", "--json", "number,headRefName,headRefOid"],
        capture_output=True, text=True, check=False,
    )
    if result.returncode != 0:
        return None
    candidates = []
    for pr in json.loads(result.stdout or "[]"):
        oid = pr["headRefOid"]
        if oid != head and resolves(oid) and is_ancestor(oid, "HEAD"):
            candidates.append((distance(oid), pr))
    if not candidates:
        return None
    pr = min(candidates, key=lambda item: item[0])[1]
    return f"origin/{pr['headRefName']}", f"stacked on PR #{pr['number']}"


def remote_parent(head: str, main_ref: str) -> str | None:
    """Nearest pushed branch that HEAD builds on and main does not contain yet."""
    upstream = git("rev-parse", "--abbrev-ref", "@{upstream}", ok=(0, 128)).stdout.strip()
    skip = {"origin/main", "origin/master", "origin", upstream}
    lines = out("for-each-ref", "refs/remotes/origin",
                "--format=%(refname:short) %(objectname) %(symref)").splitlines()
    candidates = []
    for line in lines:
        name, oid, *symref = line.split()
        if symref or name in skip or oid == head:
            continue
        if is_ancestor(oid, "HEAD") and not is_ancestor(oid, main_ref):
            candidates.append((distance(oid), name))
    return min(candidates)[1] if candidates else None


def detect_base(named: str | None, use_gh: bool) -> tuple[str, str]:
    if named:
        if not resolves(named):
            raise GitError(f"base {named!r} does not resolve")
        return named, "named"
    head = out("rev-parse", "HEAD")
    if use_gh:
        found = pr_parent(head)
        if found:
            return found
    main_ref = default_base()
    parent = remote_parent(head, main_ref)
    if parent:
        return parent, "stacked on a pushed branch with no PR"
    return main_ref, "default"


def behind_line(base: str) -> str:
    behind, _ahead = out("rev-list", "--left-right", "--count", f"{base}...HEAD").split()
    if behind == "0":
        return "0"
    merge = git("merge-tree", "--write-tree", "--name-only", "--no-messages", base, "HEAD", ok=(0, 1, 129))
    if merge.returncode == 129:
        conflicts = "not checked (git older than 2.38)"
    elif merge.returncode == 1:
        conflicts = ", ".join(merge.stdout.split()[1:]) or "unknown"
    else:
        conflicts = "none"
    theirs = set(out("diff", "--name-only", f"HEAD...{base}").splitlines())
    ours = set(out("diff", "--name-only", f"{base}...HEAD").splitlines())
    shared = ", ".join(sorted(theirs & ours)) or "none"
    return f"{behind} commits, conflicts: {conflicts}, shared files: {shared}"


def template() -> str:
    for path in TEMPLATES:
        if git("cat-file", "-e", f"HEAD:{path}", ok=(0, 128)).returncode == 0:
            return path
    return "none"


def package_scripts() -> list[str]:
    path = Path("package.json")
    if not path.is_file():
        return []
    try:
        scripts = json.loads(path.read_text(encoding="utf-8")).get("scripts", {})
    except json.JSONDecodeError:
        return ["package.json: not valid JSON"]
    return [f"package.json scripts: {key} = {value}"
            for key, value in scripts.items() if SCRIPT_KEYS.search(key)]


def workflow_runs() -> list[str]:
    lines = []
    for path in sorted(Path(".github/workflows").glob("*.y*ml")):
        text = path.read_text(encoding="utf-8").splitlines()
        index = 0
        while index < len(text):
            match = re.match(r"^(\s*)(-\s+)?run:\s*(.*)$", text[index])
            index += 1
            if not match:
                continue
            value = match.group(3).strip()
            if value and value[0] not in "|>":
                lines.append(f"{path}: {value}")
                continue
            indent = len(match.group(1)) + len(match.group(2) or "")
            while index < len(text) and (not text[index].strip()
                                         or len(text[index]) - len(text[index].lstrip()) > indent):
                if text[index].strip():
                    lines.append(f"{path}: {text[index].strip()}")
                index += 1
    return lines


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--base", help="base branch the user named; skips detection")
    parser.add_argument("--no-fetch", action="store_true", help="do not run git fetch")
    parser.add_argument("--no-gh", action="store_true", help="skip the open-PR probe")
    args = parser.parse_args(argv)
    try:
        if not args.no_fetch:
            git("fetch", "--quiet", "origin", ok=(0, 1, 128))
        head = out("rev-parse", "--abbrev-ref", "HEAD")
        base, reason = detect_base(args.base, not args.no_gh)
        print(f"Head: {head}")
        print(f"Base: {base} ({reason})")
        print(f"Behind base: {behind_line(base)}")
    except GitError as exc:
        print(f"gather: {exc}", file=sys.stderr)
        return 2
    print(f"Template: {template()}")
    commands = package_scripts() + workflow_runs()
    print("Commands:" if commands else "Commands: none found in package.json or .github/workflows")
    for line in commands:
        print(f"  {line}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
