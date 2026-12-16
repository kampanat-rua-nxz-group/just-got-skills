#!/usr/bin/env python3
"""List the TBD, TBC, and @TBD lines in Markdown outlines with their branch path.

Usage:
    python3 list_tbd.py outline.md [more.md ...]
    python3 list_tbd.py testCases/ [spec.ts ...]

Prints one line per open case:
    outline.md:42: Root > Validation Cases > POST /x > limit > Sample input: ... > TBD
For a spec file or folder (*.spec.ts, *.test.ts and the .js forms), prints each
line with TBD, TBC, test.skip or test.fixme:
    testCases/refund/limit.spec.ts:7: test.skip('unknown field @TBD', ...)
Exits 0 when it finds open cases, 1 when it finds none, 2 on a read error.
"""

import os
import re
import sys

OPEN_RE = re.compile(r"\bTB[DC]\b", re.IGNORECASE)
SPEC_OPEN_RE = re.compile(r"\bTB[DC]\b|\btest\.(skip|fixme)\b", re.IGNORECASE)
SPEC_SUFFIXES = (".spec.ts", ".test.ts", ".spec.js", ".test.js")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.*)$")
BULLET_RE = re.compile(r"^(\s*)-\s+(.*)$")


def open_cases(text):
    """Yield (line number, path) for each line that marks an open case."""
    # Stack of (depth, title). Headings use depth 0..5, bullets nest below them.
    stack = []
    bullet_base = 1
    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.rstrip()
        heading = HEADING_RE.match(line)
        bullet = BULLET_RE.match(line)
        if heading:
            depth = len(heading.group(1)) - 1
            title = heading.group(2).strip()
            bullet_base = depth + 1
        elif bullet:
            depth = bullet_base + len(bullet.group(1).replace("\t", "  ")) // 2
            title = bullet.group(2).strip()
        else:
            continue
        while stack and stack[-1][0] >= depth:
            stack.pop()
        stack.append((depth, title))
        # Coverage Gaps only repeats open cases listed elsewhere in the outline.
        in_gaps = len(stack) > 1 and stack[1][1].startswith("Coverage Gaps")
        if OPEN_RE.search(title) and not in_gaps:
            yield lineno, " > ".join(t for _, t in stack)


def spec_cases(text):
    """Yield (line number, stripped line) for each open line in a spec file."""
    for lineno, raw in enumerate(text.splitlines(), 1):
        if SPEC_OPEN_RE.search(raw):
            yield lineno, raw.strip()


def expand(paths):
    """Replace each folder with the spec files under it, sorted."""
    for path in paths:
        if os.path.isdir(path):
            for folder, dirs, files in sorted(os.walk(path)):
                dirs[:] = sorted(d for d in dirs if d != "node_modules")
                for name in sorted(files):
                    if name.endswith(SPEC_SUFFIXES):
                        yield os.path.join(folder, name)
        else:
            yield path


def main(paths):
    if not paths:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    found = 0
    for path in expand(paths):
        try:
            with open(path, encoding="utf-8") as handle:
                text = handle.read()
        except OSError as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 2
        cases = open_cases(text) if path.endswith(".md") else spec_cases(text)
        for lineno, case_path in cases:
            print(f"{path}:{lineno}: {case_path}")
            found += 1
    if not found:
        print("No TBD or TBC cases found", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
