from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/testing/impact/SKILL.md"
SCRIPT = ROOT / "skills/testing/impact/scripts/changes.py"


def git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), *args], capture_output=True, text=True, check=True,
    ).stdout.strip()


class ChangesTest(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.repo = Path(self.tmp.name)
        git(self.repo, "init", "-q", "-b", "main")
        git(self.repo, "config", "user.email", "t@example.com")
        git(self.repo, "config", "user.name", "t")
        self.write("src/refund.ts",
                   "export function calcRefund(a: number) {\n  return a;\n}\n"
                   "export const OLD_LIMIT = 5;\n"
                   "export interface Refund {\n  id: string;\n}\n")
        self.write("src/caller.ts", "import { calcRefund } from './refund';\ncalcRefund(1);\n")
        self.write("tests/refund.spec.ts", "import { calcRefund } from '../src/refund';\n")
        git(self.repo, "add", ".")
        git(self.repo, "commit", "-q", "-m", "init")
        git(self.repo, "checkout", "-q", "-b", "feat/refund")

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, name: str, text: str):
        path = self.repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def run_changes(self, *args: str):
        return subprocess.run(
            [sys.executable, str(SCRIPT), *args],
            capture_output=True, text=True, check=False, cwd=self.repo,
        )

    def test_lists_commits_files_and_symbols_with_callers(self):
        self.write("src/refund.ts",
                   "export function calcRefund(a: number, fee = 0) {\n  return a - fee;\n}\n"
                   "export const NEW_LIMIT = 10;\n"
                   "export interface Refund {\n  id: string;\n}\n")
        git(self.repo, "commit", "-q", "-am", "feat: fee")
        self.write("src/extra.ts", "export async function retryRefund() {}\n")

        result = self.run_changes("--base", "main")

        self.assertEqual(result.returncode, 0, result.stderr)
        out = result.stdout
        self.assertRegex(out, r"Merge base: [0-9a-f]{7,}")
        self.assertIn("feat: fee", out)
        self.assertIn("M src/refund.ts", out)
        self.assertIn("? src/extra.ts", out)
        self.assertIn("changed: calcRefund (src/refund.ts) used in 2 files: src/caller.ts, tests/refund.spec.ts", out)
        self.assertIn("deleted: OLD_LIMIT (src/refund.ts) used in 0 files", out)
        self.assertIn("added: NEW_LIMIT (src/refund.ts)", out)
        self.assertIn("added: retryRefund (src/extra.ts)", out)
        self.assertNotIn("Refund (", out.replace("calcRefund (", "").replace("retryRefund (", ""))

    def test_python_counts_only_top_level_defs(self):
        self.write("tool.py", "def run():\n    def helper():\n        pass\n\nclass Box:\n    def open(self):\n        pass\n")

        result = self.run_changes("--base", "main")

        self.assertIn("added: run (tool.py)", result.stdout)
        self.assertIn("added: Box (tool.py)", result.stdout)
        self.assertNotIn("helper", result.stdout)
        self.assertNotIn("added: open", result.stdout)

    def test_unknown_base_exits_two(self):
        result = self.run_changes("--base", "no-such-ref")

        self.assertEqual(result.returncode, 2)
        self.assertIn("no-such-ref", result.stderr)


class ImpactSkillUsesChangesTest(unittest.TestCase):
    def test_step_one_runs_the_script(self):
        text = SKILL.read_text(encoding="utf-8")
        self.assertIn("scripts/changes.py", text)
        self.assertLess(text.index("scripts/changes.py"), text.index("**Name the safety fact.**"))


if __name__ == "__main__":
    unittest.main()
