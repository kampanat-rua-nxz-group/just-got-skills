#!/usr/bin/env python3
"""Inventory the conventions a copigot review starts from, in one call.

Usage:
    python3 discover.py <file-or-folder>

Run from the repo root. Prints one line per fact:
  config:  Playwright, ESLint, Prettier, TypeScript and commitlint files
  rules:   .qa-rules/ files, AGENTS.md, CLAUDE.md
  script:  package.json scripts for lint, test, typecheck and format
  dependency: test, schema and lint packages with their versions
  target:  the path and its spec file count
  tag:     each @tag used in the target's specs, most used first
  stacked above: local branches built on HEAD that change files in the target
Read-only. Exit 0, or 2 when the target does not exist.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

CONFIG_GLOBS = (
    "playwright.config.*", "eslint.config.*", ".eslintrc*", ".prettierrc*", "prettier.config.*",
    "tsconfig*.json", "commitlint.config.*", ".commitlintrc*",
)
RULE_FILES = ("AGENTS.md", "CLAUDE.md")
SCRIPT_KEYS = re.compile(r"lint|test|type|tsc|format|prettier|check", re.IGNORECASE)
DEPENDENCIES = re.compile(
    r"^(@playwright/test|playwright|typescript|zod|ajv|joi|yup|@sinclair/typebox|eslint|"
    r"eslint-plugin-playwright|@typescript-eslint/.*|prettier|allure-playwright|.*testrail.*)$"
)
SPEC_SUFFIXES = (".spec.ts", ".test.ts", ".spec.js", ".test.js")
TAG = re.compile(r"(?<![\w@])@[A-Za-z][\w-]*")


def git(*args: str) -> str:
    result = subprocess.run(["git", *args], capture_output=True, text=True, check=False)
    return result.stdout if result.returncode == 0 else ""


def config_lines() -> list[str]:
    lines = []
    for pattern in CONFIG_GLOBS:
        for path in sorted(Path(".").glob(pattern)):
            detail = ""
            if path.name.startswith("playwright.config"):
                match = re.search(r"testDir\s*:\s*['\"]([^'\"]+)", path.read_text(encoding="utf-8"))
                detail = f" (testDir {match.group(1)})" if match else ""
            lines.append(f"config: {path}{detail}")
    rules = sorted(str(path) for path in Path(".qa-rules").rglob("*") if path.is_file()) if Path(".qa-rules").is_dir() else []
    rules += [name for name in RULE_FILES if Path(name).is_file()]
    lines += [f"rules: {path}" for path in rules]
    return lines


def package_lines() -> list[str]:
    path = Path("package.json")
    if not path.is_file():
        return ["package.json: none"]
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return ["package.json: not valid JSON"]
    lines = [f"script: {key} = {value}" for key, value in data.get("scripts", {}).items()
             if SCRIPT_KEYS.search(key)]
    deps = {**data.get("dependencies", {}), **data.get("devDependencies", {})}
    lines += [f"dependency: {name} {version}" for name, version in sorted(deps.items())
              if DEPENDENCIES.match(name)]
    return lines


def spec_files(target: Path) -> list[Path]:
    if target.is_file():
        return [target]
    return sorted(path for path in target.rglob("*")
                  if path.name.endswith(SPEC_SUFFIXES) and "node_modules" not in path.parts)


def tag_lines(specs: list[Path]) -> list[str]:
    counts: Counter[str] = Counter()
    for path in specs:
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            if re.search(r"\b(test|describe)(\.\w+)?\(", line) or "tag:" in line:
                counts.update(TAG.findall(line))
    return [f"tag: {tag} x{count}" for tag, count in sorted(counts.items(), key=lambda item: (-item[1], item[0]))]


def stacked_lines(target: str) -> list[str]:
    current = git("rev-parse", "--abbrev-ref", "HEAD").strip()
    branches = git("branch", "--contains", "HEAD", "--format=%(refname:short)").split()
    lines = []
    for branch in branches:
        if branch == current:
            continue
        changed = git("diff", "--name-only", f"HEAD...{branch}", "--", target).splitlines()
        if changed:
            lines.append(f"stacked above: {branch} changes {', '.join(changed)}")
    return lines or ["stacked above: none"]


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    target = Path(argv[0])
    if not target.exists():
        print(f"discover: target {argv[0]!r} does not exist", file=sys.stderr)
        return 2
    specs = spec_files(target)
    lines = config_lines() + package_lines()
    lines.append(f"target: {argv[0]} ({len(specs)} spec files)")
    lines += tag_lines(specs) + stacked_lines(argv[0])
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
