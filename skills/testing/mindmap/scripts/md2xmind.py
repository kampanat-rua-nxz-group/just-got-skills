#!/usr/bin/env python3
"""md2xmind - Convert a use-case Markdown outline to an XMind file (2020+ JSON format).

Stdlib only. Produces content.json + metadata.json — native XMind 2020+ / 26.x
format with full note support.

Outline conventions:
    # Title            root topic (first heading only)
    ## / ### Heading   branch topics (heading depth = tree depth)
    - Topic text       topic; nesting via 2-space indentation
    > note text        attaches a plain note to the preceding topic
    **text**           emphasis in Markdown only (plain XMind title)
    [!]                legacy exclamation marker
    [P1]..[P3]         priority marker token in a title (stripped)
    @label             label token in a title (stripped)

Usage:
    python3 md2xmind.py outline.md -o output.xmind
    python3 md2xmind.py outline.md --check     # nesting lint only, no output
    python3 md2xmind.py outline.md --gaps      # draft the Coverage Gaps branch, no output
"""

import argparse
import json
import re
import sys
import uuid
import zipfile

MARKER_RE = re.compile(r"\[P([1-9])\]")
LABEL_RE = re.compile(r"@([\w-]+)")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.*)$")
BULLET_RE = re.compile(r"^(\s*)-\s+(.*)$")
NOTE_RE = re.compile(r"^\s*>\s?(.*)$")
SPACE_RE = re.compile(r"\s{2,}")
BREAK_RE = re.compile(r"\s*<br>\s*")
BOLD_RE = re.compile(r"\*\*(.+?)\*\*")


class Topic:
    __slots__ = ("title", "note_lines", "markers", "labels", "children")

    def __init__(self, title):
        self.title = title
        self.note_lines = []
        self.markers = []
        self.labels = []
        self.children = []

    @classmethod
    def from_text(cls, text):
        """Build a Topic from raw title text, extracting [Pn] and @label tokens."""
        markers = []
        if "[P" in text:
            markers = [f"priority-{m}" for m in MARKER_RE.findall(text)]
            text = MARKER_RE.sub("", text)
        if "[!]" in text:
            markers.append("symbol-exclam")
            text = text.replace("[!]", "")
        labels = []
        if "@" in text:
            labels = LABEL_RE.findall(text)
            text = LABEL_RE.sub("", text)
        text = BOLD_RE.sub(r"\1", text)
        title = SPACE_RE.sub(" ", text).strip()
        # <br> token → real newline (multi-line topic titles)
        if "<br>" in title:
            title = BREAK_RE.sub("\n", title)
        if not title:
            raise ValueError(f"Topic with empty title after token stripping: {text!r}")
        topic = cls(title)
        topic.markers = markers
        topic.labels = labels
        return topic


def parse_outline(text):
    """Parse Markdown outline into a root Topic. Raises ValueError on bad input."""
    root = None
    # Stack of (depth, topic); headings use depth 0..5, bullets nest below them.
    stack = []
    last_topic = None
    in_frontmatter = False
    # Bullets anchor to the most recent heading, not to the previous bullet —
    # otherwise same-indent siblings chain as children.
    bullet_base = 1

    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.rstrip()
        if lineno == 1 and line == "---":
            in_frontmatter = True
            continue
        if in_frontmatter:
            if line == "---":
                in_frontmatter = False
            continue
        if not line.strip():
            continue

        note = NOTE_RE.match(line)
        if note:
            if last_topic is None:
                raise ValueError(f"Line {lineno}: note with no preceding topic")
            last_topic.note_lines.append(note.group(1))
            continue

        heading = HEADING_RE.match(line)
        if heading:
            depth = len(heading.group(1)) - 1
            topic = Topic.from_text(heading.group(2))
            if depth == 0:
                if root is not None:
                    raise ValueError(f"Line {lineno}: multiple '#' root headings")
                root = topic
                stack = [(0, root)]
            else:
                if root is None:
                    raise ValueError(f"Line {lineno}: heading before '#' root")
                while stack and stack[-1][0] >= depth:
                    stack.pop()
                if not stack:
                    raise ValueError(f"Line {lineno}: heading depth skips levels")
                stack[-1][1].children.append(topic)
                stack.append((depth, topic))
            bullet_base = depth + 1
            last_topic = topic
            continue

        bullet = BULLET_RE.match(line)
        if bullet:
            if root is None:
                raise ValueError(f"Line {lineno}: bullet before '#' root heading")
            indent = len(bullet.group(1).replace("\t", "  "))
            depth = bullet_base + indent // 2
            topic = Topic.from_text(bullet.group(2))
            # Re-anchor: pop bullet levels deeper than this one.
            while stack and stack[-1][0] >= depth:
                stack.pop()
            if not stack:
                raise ValueError(f"Line {lineno}: bullet indentation out of range")
            stack[-1][1].children.append(topic)
            stack.append((depth, topic))
            last_topic = topic
            continue

        raise ValueError(f"Line {lineno}: unrecognized outline line: {line!r}")

    if root is None:
        raise ValueError("Outline has no '#' root heading")
    return root


CONTINUE_LEAF_RE = re.compile(r"\bcontinue$", re.IGNORECASE)
MAX_JOURNEY_DEPTH = 10


def indent_jumps(text):
    """Return lines whose bullet indent grows by more than 2 spaces over the line above.

    md2xmind still nests them, but qack-mind create_map needs 2-space steps (0083).
    """
    problems = []
    previous = None
    in_frontmatter = False
    for lineno, raw in enumerate(text.splitlines(), 1):
        if lineno == 1 and raw.rstrip() == "---":
            in_frontmatter = True
            continue
        if in_frontmatter:
            in_frontmatter = raw.rstrip() != "---"
            continue
        if HEADING_RE.match(raw.rstrip()):
            previous = None
            continue
        bullet = BULLET_RE.match(raw.rstrip())
        if not bullet:
            continue
        indent = len(bullet.group(1).replace("\t", "  "))
        limit = 0 if previous is None else previous + 2
        if indent > limit:
            problems.append(f"Line {lineno}: indent grows from {previous or 0} to {indent} spaces; nest one level (2 spaces) at a time")
        previous = indent
    return problems


def lint_outline(root):
    """Return nesting problems in Business Scenarios and Journey trees.

    Flags a `continue` leaf, two or more gates (titles ending in "?") under one
    parent, and a Journey deeper than MAX_JOURNEY_DEPTH levels.
    """
    problems = []

    def depth(topic):
        return 1 + max((depth(child) for child in topic.children), default=0)

    def walk(topic, path):
        gates = [child.title for child in topic.children if child.title.endswith("?")]
        if len(gates) > 1:
            problems.append(
                f"{path}: gates listed flat under one parent; nest each gate "
                f"inside the previous gate's passing branch: {gates}"
            )
        for child in topic.children:
            child_path = f"{path} > {child.title}"
            if not child.children and CONTINUE_LEAF_RE.search(child.title):
                problems.append(
                    f"{child_path}: 'continue' leaf; make the passing condition a "
                    "node and nest the next gate inside it"
                )
            walk(child, child_path)

    for branch in root.children:
        title = branch.title
        if title.startswith("Business Scenarios") or title.startswith("Journey:"):
            walk(branch, title)
        if title.startswith("Journey:") and depth(branch) - 1 > MAX_JOURNEY_DEPTH:
            problems.append(
                f"{title}: {depth(branch) - 1} levels deep; split it by phase into "
                f"numbered Journeys of at most {MAX_JOURNEY_DEPTH} levels"
            )
    return problems


def coverage_gaps(root):
    """Return the Coverage Gaps branch, drafted from the other trees, as Markdown lines.

    Lists @TBD forks, @observed forks, and gates in Business Scenarios or a
    Journey whose only child is the passing branch (no failure sibling).
    Skipped gates live in Open Questions / Notes as prose, so they stay manual.
    """
    tbd, observed, no_fail = [], [], []

    def walk(topic, path, in_flow):
        for child in topic.children:
            child_path = f"{path} > {child.title}" if path else child.title
            if "TBD" in child.labels:
                tbd.append(child_path)
            if "observed" in child.labels:
                observed.append(child_path)
            if in_flow and child.title.endswith("?") and len(child.children) == 1:
                no_fail.append(child_path)
            walk(child, child_path, in_flow)

    for branch in root.children:
        if branch.title.startswith("Coverage Gaps"):
            continue
        in_flow = branch.title.startswith(("Business Scenarios", "Journey:"))
        walk(branch, branch.title, in_flow)
    lines = ["## Coverage Gaps"]
    for title, items in (("TBD-tagged forks", tbd), ("observed forks", observed),
                         ("Continuation with no fail fork", no_fail)):
        if items:
            lines.append(f"- {title}")
            lines += [f"  - {item}" for item in items]
    return lines


def new_id():
    return str(uuid.uuid4())


def topic_to_dict(topic):
    d = {
        "id": new_id(),
        "class": "topic",
        "title": topic.title,
    }
    if topic.note_lines:
        d["notes"] = {"plain": {"content": "\n".join(topic.note_lines)}}
    if topic.markers:
        d["markers"] = [{"markerId": m} for m in topic.markers]
    if topic.labels:
        d["labels"] = topic.labels
    if topic.children:
        d["children"] = {"attached": [topic_to_dict(c) for c in topic.children]}
    return d


def build_content_json(root):
    root_dict = topic_to_dict(root)
    root_dict["structureClass"] = "org.xmind.ui.logic.right"
    sheet = {
        "id": new_id(),
        "revisionId": new_id(),
        "class": "sheet",
        "title": "Sheet 1",
        "topicOverlapping": "overlap",
        "extensions": [
            {
                "provider": "org.xmind.ui.skeleton.structure.style",
                "content": {"centralTopic": "org.xmind.ui.logic.right"},
            }
        ],
        "rootTopic": root_dict,
    }
    return json.dumps([sheet], ensure_ascii=False, separators=(",", ":"))


METADATA_JSON = json.dumps({
    "dataStructureVersion": "2",
    "creator": {
        "name": "md2xmind",
        "version": "2.0.0",
        "platform": "python",
    },
    "layoutEngineVersion": "3",
})

MANIFEST_JSON = json.dumps({
    "file-entries": {
        "content.json": {},
        "metadata.json": {},
    }
})


def write_xmind(content_json, out_path):
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("content.json", content_json)
        zf.writestr("metadata.json", METADATA_JSON)
        zf.writestr("manifest.json", MANIFEST_JSON)


def main():
    description = (__doc__ or "Convert a Markdown outline to an XMind file.").splitlines()[0]
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("outline", help="Markdown outline file")
    parser.add_argument("-o", "--output", help="Output .xmind path")
    parser.add_argument(
        "--check", action="store_true",
        help="Lint Business Scenarios and Journey nesting; write nothing",
    )
    parser.add_argument(
        "--gaps", action="store_true",
        help="Print a Coverage Gaps draft from the other trees; write nothing",
    )
    args = parser.parse_args()
    if not args.check and not args.gaps and not args.output:
        parser.error("-o/--output is required unless --check or --gaps is given")

    try:
        with open(args.outline, encoding="utf-8") as fh:
            text = fh.read()
        root = parse_outline(text)
    except (OSError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)

    if args.gaps:
        print("\n".join(coverage_gaps(root)))
        return
    problems = lint_outline(root)
    jumps = indent_jumps(text)
    if args.check:
        for jump in jumps:
            print(f"Indent: {jump}", file=sys.stderr)
        if jumps:
            sys.exit(1)
        for problem in problems:
            print(f"Nesting: {problem}", file=sys.stderr)
        if problems:
            sys.exit(1)
        print(f"Nesting OK: {args.outline}")
        return
    for problem in problems + jumps:
        print(f"Warning: {problem}", file=sys.stderr)

    content = build_content_json(root)
    try:
        write_xmind(content, args.output)
    except OSError as exc:
        print(f"Error writing {args.output}: {exc}", file=sys.stderr)
        sys.exit(1)

    def count(t):
        return 1 + sum(count(c) for c in t.children)

    print(f"Created: {args.output} ({count(root)} topics)")


if __name__ == "__main__":
    main()
