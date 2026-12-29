from pathlib import Path
import os
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/dev/gcm/SKILL.md"
SCRIPT = ROOT / "skills/dev/gcm/scripts/scope_check.py"


def git(repo: Path, *args: str, env: dict | None = None) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True, text=True, check=True, env=env,
    ).stdout.strip()


def lines(count: int) -> str:
    return "".join(f"line {number}\n" for number in range(count))


def base_tree(repo: Path, files: dict[str, str]) -> str:
    """Write files and record them as a tree with a throwaway index (no refs, no real index)."""
    for name, text in files.items():
        path = repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    env = {**os.environ, "GIT_INDEX_FILE": str(repo / ".git" / "fixture-index")}
    git(repo, "update-index", "--add", *files, env=env)
    return git(repo, "write-tree", env=env)


def run(repo: Path, *args: str):
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        capture_output=True, text=True, check=False, cwd=repo,
    )


class ScopeCheckTest(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.repo = Path(self.tmp.name)
        git(self.repo, "init", "-q")
        self.base = base_tree(self.repo, {
            ".gitignore": "node_modules/\n",
            "package.json": '{"name": "demo"}\n',
            "README.md": "# demo\n",
            "testCases/refund/limit.spec.ts": lines(990),
            "supports/refund.service.ts": lines(10),
        })

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, name: str, text: str):
        path = self.repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def check(self, *extra: str):
        return run(self.repo, "--base", self.base,
                   "--allow", "testCases", "--allow", "supports", *extra)

    def test_flags_package_json_and_a_spec_crossing_1000_lines(self):
        self.write("package.json", '{"name": "demo", "version": "2"}\n')
        self.write("testCases/refund/limit.spec.ts", lines(1010))
        self.write("testCases/refund/new.spec.ts", lines(5))

        result = self.check()

        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("watch list: package.json", result.stdout)
        self.assertIn(
            "crossed 1000 lines: testCases/refund/limit.spec.ts (990 -> 1010)",
            result.stdout,
        )
        self.assertNotIn("new.spec.ts", result.stdout)

    def test_flags_changed_and_new_files_outside_allowed_folders(self):
        self.write("README.md", "# demo\nmore\n")
        self.write("docs/notes.md", "note\n")

        result = self.check()

        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("outside scope: README.md", result.stdout)
        self.assertIn("outside scope: docs/notes.md", result.stdout)

    def test_flags_a_deleted_file_outside_scope(self):
        (self.repo / "supports/refund.service.ts").unlink()

        result = run(self.repo, "--base", self.base, "--allow", "testCases")

        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("outside scope: supports/refund.service.ts (deleted)", result.stdout)

    def test_change_inside_scope_is_clean_and_ignored_files_are_skipped(self):
        self.write("testCases/refund/limit.spec.ts", lines(995))
        self.write("node_modules/pkg/index.js", "x\n")

        result = self.check()

        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("clean", result.stdout)
        self.assertNotIn("node_modules", result.stdout)

    def test_without_allow_only_the_watch_list_is_checked(self):
        self.write("README.md", "# demo\nmore\n")
        self.write(".env.local", "X=1\n")

        result = run(self.repo, "--base", self.base)

        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("watch list: .env.local", result.stdout)
        self.assertNotIn("README.md", result.stdout)

    def test_unknown_base_exits_two(self):
        result = run(self.repo, "--base", "no-such-ref")

        self.assertEqual(result.returncode, 2)
        self.assertIn("no-such-ref", result.stderr)

    def test_modified_binary_file_does_not_stop_the_check(self):
        image = self.repo / "docs/a.png"
        image.parent.mkdir()
        image.write_bytes(b"\x89PNG\x00\xff\xfe")
        env = {**os.environ, "GIT_INDEX_FILE": str(self.repo / ".git" / "fixture-index")}
        git(self.repo, "update-index", "--add", "docs/a.png", env=env)
        base = git(self.repo, "write-tree", env=env)
        image.write_bytes(b"\x89PNG\x00\xff\xfd" + b"\n" * 1200)
        self.write("docs/note.md", "1" * 16 + "\n")

        result = run(self.repo, "--base", base, "--allow", "docs", "--secrets")

        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("secret/PII?: docs/note.md:1 (long digit run)", result.stdout)
        self.assertNotIn("a.png", result.stdout)

    def test_os_junk_file_is_reported_inside_an_allowed_folder(self):
        self.write("docs/.DS_Store", "x")
        self.write("docs/Thumbs.db", "x")

        result = run(self.repo, "--base", self.base, "--allow", "docs")

        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("junk file: docs/.DS_Store", result.stdout)
        self.assertIn("junk file: docs/Thumbs.db", result.stdout)


class GcmScopeStepTest(unittest.TestCase):
    def test_gcm_runs_the_scope_check_before_grouping(self):
        text = SKILL.read_text(encoding="utf-8")
        self.assertIn("scripts/scope_check.py", text)
        self.assertIn("--allow", text)
        self.assertLess(text.index("scope_check.py"), text.index("**Single concern or many?**"))


if __name__ == "__main__":
    unittest.main()
