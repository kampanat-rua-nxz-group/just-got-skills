from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/dev/pr/SKILL.md"
SCRIPT = ROOT / "skills/dev/pr/scripts/check_body.py"

READY = """## Scope
In: `specs/`
Files outside scope: `package.json` (new script)

## Test evidence
- Command: `npx playwright test specs/a.spec.ts --retries=0`
- Result: 2 passed, 0 failed
- Repeat-each (5x, retries=0): `npx playwright test specs/a.spec.ts --repeat-each=5 --retries=0`, ran 10: passed 10, failed 0, flaky 0, skipped 0

## Checklist
"""


def git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), *args], capture_output=True, text=True, check=True,
    ).stdout.strip()


def commit(repo: Path, files: dict[str, str], message: str) -> None:
    for name, text in files.items():
        path = repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        git(repo, "add", name)
    git(repo, "commit", "-q", "-m", message)


class CheckBodyTest(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.repo = Path(self.tmp.name)
        git(self.repo, "init", "-q", "-b", "main")
        git(self.repo, "config", "user.email", "t@example.com")
        git(self.repo, "config", "user.name", "t")
        commit(self.repo, {"playwright.config.ts": "export default {}\n", "package.json": "{}\n"}, "init")
        git(self.repo, "checkout", "-q", "-b", "feat/a")
        commit(self.repo, {
            "specs/a.spec.ts": "test('one', async () => {})\ntest('two', async () => {})\n",
            "package.json": '{"scripts": {}}\n',
        }, "test: a")

    def tearDown(self):
        self.tmp.cleanup()

    def check(self, body: str, *args: str):
        return subprocess.run(
            [sys.executable, str(SCRIPT), "--base", "main", "--allow", "specs/", *args, "-"],
            input=body, capture_output=True, text=True, check=False, cwd=self.repo,
        )

    def test_complete_body_is_ready(self):
        result = self.check(READY)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("Ready: yes", result.stdout)

    def test_unnamed_file_outside_scope_is_not_ready(self):
        result = self.check(READY.replace("`package.json` (new script)", "none"))
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("not named in ## Scope: package.json", result.stdout)
        self.assertIn("Ready: no", result.stdout)

    def test_a_longer_file_name_does_not_count_as_naming_the_file(self):
        result = self.check(READY.replace("`package.json`", "`old-package.json`"))
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("not named in ## Scope: package.json", result.stdout)

    def test_file_named_only_in_another_section_is_not_ready(self):
        body = READY.replace("`package.json` (new script)", "none") + "- package.json\n"
        self.assertIn("not named in ## Scope: package.json", self.check(body).stdout)

    def test_missing_repeat_each_is_not_ready(self):
        body = "\n".join(line for line in READY.splitlines() if "Repeat-each" not in line)
        result = self.check(body)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("Repeat-each: missing", result.stdout)
        self.assertIn("Run result: ok", result.stdout)

    def test_repeat_each_with_a_flaky_or_failed_test_is_not_ready(self):
        for old, new in (("flaky 0", "flaky 1"), ("passed 10, failed 0", "passed 9, failed 1")):
            with self.subTest(new=new):
                result = self.check(READY.replace(old, new))
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertIn("Repeat-each: not clean", result.stdout)

    def test_not_run_and_template_comment_are_not_a_result(self):
        for value in ("not run (needs stg)", "<!-- e.g. 42 passed, 0 failed, 0 flaky -->"):
            with self.subTest(value=value):
                result = self.check(READY.replace("2 passed, 0 failed", value))
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertIn("Run result: missing", result.stdout)

    def test_result_on_nested_bullets_counts(self):
        body = READY.replace("- Result: 2 passed, 0 failed", "- Result:\n  - Ops: 2 passed")
        self.assertEqual(self.check(body).returncode, 0)

    def test_branch_without_new_tests_needs_no_run_evidence(self):
        git(self.repo, "checkout", "-q", "main")
        git(self.repo, "checkout", "-q", "-b", "chore/b")
        commit(self.repo, {"specs/data.json": "{}\n"}, "chore: b")
        result = self.check("## Scope\nIn: `specs/`\n")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("Repeat-each: n/a", result.stdout)

    def test_unknown_base_exits_two(self):
        result = self.check(READY, "--base", "no-such-ref")
        self.assertEqual(result.returncode, 2)
        self.assertIn("no-such-ref", result.stderr)


class PrSkillUsesCheckBodyTest(unittest.TestCase):
    def test_skill_checks_the_body_before_the_output(self):
        text = SKILL.read_text(encoding="utf-8")
        self.assertIn("scripts/check_body.py", text)
        self.assertLess(text.index("scripts/check_body.py"), text.index("## Output format"))
        self.assertIn("Not ready to merge:", text)


if __name__ == "__main__":
    unittest.main()
