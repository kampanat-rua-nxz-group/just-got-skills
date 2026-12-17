from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/testing/copigot/SKILL.md"
SCRIPT = ROOT / "skills/testing/copigot/scripts/discover.py"


def git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), *args], capture_output=True, text=True, check=True,
    ).stdout.strip()


class DiscoverTest(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.repo = Path(self.tmp.name)
        git(self.repo, "init", "-q", "-b", "main")
        git(self.repo, "config", "user.email", "t@example.com")
        git(self.repo, "config", "user.name", "t")
        self.write("package.json",
                   '{"scripts": {"lint": "eslint ."}, "devDependencies": '
                   '{"@playwright/test": "1.50.0", "zod": "3.0.0", "lodash": "4"}}\n')
        self.write("playwright.config.ts", "export default { testDir: 'testCases' };\n")
        self.write("eslint.config.mjs", "export default [];\n")
        self.write("tsconfig.json", "{}\n")
        self.write(".qa-rules/naming.md", "# naming\n")
        self.write("CLAUDE.md", "# rules\n")
        self.write("testCases/refund/refund.business.spec.ts",
                   "test('refund ok @smoke @regression', async () => {});\n"
                   "test('refund fails', { tag: ['@regression'] }, async () => {});\n")
        git(self.repo, "add", ".")
        git(self.repo, "commit", "-q", "-m", "init")

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, name: str, text: str):
        path = self.repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def run_discover(self, target: str = "testCases"):
        return subprocess.run(
            [sys.executable, str(SCRIPT), target],
            capture_output=True, text=True, check=False, cwd=self.repo,
        )

    def test_prints_config_inventory_dependencies_and_tags(self):
        result = self.run_discover()

        self.assertEqual(result.returncode, 0, result.stderr)
        out = result.stdout
        for fragment in (
            "config: playwright.config.ts (testDir testCases)",
            "config: eslint.config.mjs",
            "config: tsconfig.json",
            "rules: .qa-rules/naming.md",
            "rules: CLAUDE.md",
            "script: lint = eslint .",
            "dependency: @playwright/test 1.50.0",
            "dependency: zod 3.0.0",
            "target: testCases (1 spec files)",
            "tag: @regression x2",
            "tag: @smoke x1",
        ):
            self.assertIn(fragment, out)
        self.assertNotIn("lodash", out)
        self.assertIn("stacked above: none", out)

    def test_lists_branches_stacked_above_that_change_the_target(self):
        git(self.repo, "checkout", "-q", "-b", "feat/base")
        git(self.repo, "checkout", "-q", "-b", "feat/above")
        self.write("testCases/refund/refund.business.spec.ts", "test('changed', async () => {});\n")
        self.write("docs/x.md", "x\n")
        git(self.repo, "add", ".")
        git(self.repo, "commit", "-q", "-m", "above")
        git(self.repo, "checkout", "-q", "feat/base")

        result = self.run_discover()

        self.assertIn(
            "stacked above: feat/above changes testCases/refund/refund.business.spec.ts",
            result.stdout,
        )
        self.assertNotIn("docs/x.md", result.stdout)

    def test_reports_parent_branch_with_commits_the_reviewed_branch_lacks(self):
        # Observation 0100: the branch forked from an older commit of its parent,
        # and the parent later fixed files the review then flagged again.
        git(self.repo, "checkout", "-q", "-b", "feat/parent")
        self.write("testCases/refund/helper.ts", "export const a = 1;\n")
        git(self.repo, "add", ".")
        git(self.repo, "commit", "-q", "-m", "parent work")
        git(self.repo, "checkout", "-q", "-b", "feat/child")
        self.write("testCases/refund/child.spec.ts", "test('c', async () => {});\n")
        git(self.repo, "add", ".")
        git(self.repo, "commit", "-q", "-m", "child work")
        git(self.repo, "checkout", "-q", "feat/parent")
        self.write("testCases/refund/helper.ts", "export const a = 2;\n")
        git(self.repo, "add", ".")
        git(self.repo, "commit", "-q", "-m", "parent fix")
        fix = git(self.repo, "rev-parse", "--short", "HEAD")
        git(self.repo, "checkout", "-q", "feat/child")

        result = self.run_discover()

        self.assertIn(
            f"behind parent: feat/parent has 1 commit(s) not in HEAD (tip {fix}) "
            "changing testCases/refund/helper.ts",
            result.stdout,
        )

    def test_sibling_off_trunk_is_not_a_parent(self):
        git(self.repo, "checkout", "-q", "-b", "feat/other")
        self.write("testCases/refund/other.ts", "x\n")
        git(self.repo, "add", ".")
        git(self.repo, "commit", "-q", "-m", "other")
        git(self.repo, "checkout", "-q", "main")
        git(self.repo, "checkout", "-q", "-b", "feat/mine")

        result = self.run_discover()

        self.assertIn("behind parent: none", result.stdout)

    def test_missing_target_exits_two(self):
        result = self.run_discover("nope")

        self.assertEqual(result.returncode, 2)
        self.assertIn("nope", result.stderr)


class CopigotSkillUsesDiscoverTest(unittest.TestCase):
    def test_skill_runs_discover_before_the_review(self):
        text = SKILL.read_text(encoding="utf-8")
        self.assertIn("scripts/discover.py", text)
        self.assertLess(text.index("scripts/discover.py"), text.index("### Step 2"))


if __name__ == "__main__":
    unittest.main()
