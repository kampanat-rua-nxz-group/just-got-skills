"""List the tests a pull request adds and removes, read from its unified diff.

Usage: python3 list_test_changes.py <full.diff>

Prints one tab-separated row per test: <added|removed> <path> <line> <name>.
The line is the head-commit line for an added test and the base line for a
removed test. A name that is removed in one place and added in another (a test
that moves, also into another file) is left out: its behavior did not change.
A renamed test shows as one removed row and one added row; the summary decides
whether the new test replaces the old one.
"""

import re
import sys

TEST_FILE = re.compile(
    r"([._](test|spec)\.[cm]?[jt]sx?$)|(_test\.go$)|((^|/)test_[^/]*\.py$)|(_test\.py$)"
)
JS_MODIFIERS = r"(?:\.(?:only|skip|fixme|fail|failing|slow|todo|concurrent))*"
JS_TEST = r"(?:^|[^\w.$])(?:it|test)" + JS_MODIFIERS
# A quoted name; a backslash escapes the next character, so \' does not end it.
QUOTED = r"(?P<q>[\"'`])(?P<name>(?:\\.|(?!(?P=q)).)*)(?P=q)"
# it.each([...])("name") or test.each`table`("name") on one line.
JS_EACH = re.compile(JS_TEST + r"\.each(?:\(.*?\)|`.*?`)\(\s*" + QUOTED)
# it.each([ or test.each` that opens a table; the name follows on a later line.
JS_EACH_OPEN = re.compile(JS_TEST + r"\.each\s*[(`]")
# The line that closes the table and names the test: ])("name" or `("name".
JS_EACH_CLOSE = re.compile(r"^\s*[\])`]+\(\s*" + QUOTED)
TEST_NAME = (
    JS_EACH,
    re.compile(JS_TEST + r"\(\s*" + QUOTED),
    re.compile(r"^func (?P<name>Test\w+)\("),
    re.compile(r"^\s*(?:async\s+)?def (?P<name>test_\w+)\("),
)
HUNK = re.compile(r"^@@ -(\d+)(?:,\d+)? \+(\d+)")


def unescape(name: str) -> str:
    return re.sub(r"\\(.)", r"\1", name)


def test_name(line: str) -> str | None:
    for pattern in TEST_NAME:
        match = pattern.search(line)
        if match:
            return unescape(match.group("name"))
    return None


def each_name(line: str, pending: int | None) -> tuple[str | None, int | None]:
    """Return (name, pending) for a line inside or opening a multi-line .each table.

    pending is the line number of an open it.each( or test.each` whose name has
    not been seen yet. The reported line is the line that opened the table.
    """
    if pending is not None:
        match = JS_EACH_CLOSE.match(line)
        if match:
            return unescape(match.group("name")), pending
        return None, pending
    return None, None


def file_path(line: str) -> str | None:
    """Return the path of a '--- a/x' or '+++ b/x' header, None for /dev/null."""
    path = line[4:].strip()
    if path == "/dev/null":
        return None
    return path[2:] if path[:2] in ("a/", "b/") else path


def test_changes(diff: str) -> list[tuple[str, str, int, str]]:
    removed: list[tuple[str, str, int, str]] = []
    added: list[tuple[str, str, int, str]] = []
    old_path = new_path = None
    old_line = new_line = 0
    in_hunk = False
    old_each = new_each = None  # open multi-line .each tables, by side

    for line in diff.splitlines():
        if line.startswith("diff --git "):
            old_path = new_path = None
            in_hunk = False
            old_each = new_each = None
            continue
        if not in_hunk and line.startswith("--- "):
            old_path = file_path(line)
            continue
        if not in_hunk and line.startswith("+++ "):
            new_path = file_path(line)
            continue
        hunk = HUNK.match(line)
        if hunk:
            in_hunk = True
            old_line, new_line = int(hunk.group(1)), int(hunk.group(2))
            old_each = new_each = None
            continue
        if not in_hunk:
            continue

        marker, code = line[:1], line[1:]
        if marker == "-":
            name, at = test_name(code), old_line
            if name is None:
                name, opened = each_name(code, old_each)
                if name is not None:
                    at, old_each = opened, None
                elif old_each is None and JS_EACH_OPEN.search(code):
                    old_each = old_line
            if name and old_path and TEST_FILE.search(old_path):
                removed.append(("removed", old_path, at, name))
            old_line += 1
        elif marker == "+":
            name, at = test_name(code), new_line
            if name is None:
                name, opened = each_name(code, new_each)
                if name is not None:
                    at, new_each = opened, None
                elif new_each is None and JS_EACH_OPEN.search(code):
                    new_each = new_line
            if name and new_path and TEST_FILE.search(new_path):
                added.append(("added", new_path, at, name))
            new_line += 1
        elif marker == " ":
            old_each = new_each = None
            old_line += 1
            new_line += 1

    removed_names = {row[3] for row in removed}
    added_names = {row[3] for row in added}
    moved = removed_names & added_names
    rows = [row for row in removed + added if row[3] not in moved]
    return list(dict.fromkeys(rows))


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: python3 list_test_changes.py <full.diff>", file=sys.stderr)
        return 2
    with open(sys.argv[1], encoding="utf-8") as handle:
        rows = test_changes(handle.read())
    for status, path, line, name in rows:
        print(f"{status}\t{path}\t{line}\t{name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
