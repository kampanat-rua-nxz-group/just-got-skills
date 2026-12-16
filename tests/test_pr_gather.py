from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/dev/pr/SKILL.md"
SCRIPT = ROOT / "skills/dev/pr/scripts/gather.py"


def git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), *args], capture_output=True, text=True, check=True,
    ).stdout.strip()


def commit(repo: Path, name: str, text: str, message: str) -> str:
    path = repo / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    git(repo, "add", name)
    git(repo, "commit", "-q", "-m", message)
    return git(repo, "rev-parse", "HEAD")


def run(repo: Path, *args: str):
    return subprocess.run(
        [sys.executable, str(SCRIPT), "--no-gh", "--no-fetch", *args],
        capture_output=True, text=True, check=False, cwd=repo,
    )


class PrGatherTest(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        top = Path(self.tmp.name)
        self.origin = top / "origin.git"
        self.repo = top / "work"
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(self.origin)], check=True)
        subprocess.run(["git", "clone", "-q", str(self.origin), str(self.repo)],
                       check=True, capture_output=True)
        git(self.repo, "config", "user.email", "t@example.com")
        git(self.repo, "config", "user.name", "t")
        git(self.repo, "checkout", "-q", "-b", "main")
        commit(self.repo, "package.json",
               '{"scripts": {"test": "playwright test", "lint": "eslint .", "start": "node x"}}\n',
               "init")
        commit(self.repo, ".github/workflows/ci.yml",
               "jobs:\n  t:\n    steps:\n      - run: npm ci\n      - run: |\n          npm test\n          npm run lint\n",
               "ci")
        git(self.repo, "push", "-q", "origin", "main")

    def tearDown(self):
        self.tmp.cleanup()

    def test_defaults_to_main_and_lists_commands_and_no_template(self):
        git(self.repo, "checkout", "-q", "-b", "feat/a")
        commit(self.repo, "a.txt", "a\n", "feat: a")

        result = run(self.repo)

        self.assertEqual(result.returncode, 0, result.stderr)
        out = result.stdout
        self.assertIn("Head: feat/a", out)
        self.assertIn("Base: origin/main (default)", out)
        self.assertIn("Behind base: 0", out)
        self.assertIn("Template: none", out)
        self.assertIn("package.json scripts: test = playwright test", out)
        self.assertIn("package.json scripts: lint = eslint .", out)
        self.assertNotIn("start = node x", out)
        self.assertIn(".github/workflows/ci.yml: npm ci", out)
        self.assertIn(".github/workflows/ci.yml: npm test", out)
        self.assertIn(".github/workflows/ci.yml: npm run lint", out)

    def test_picks_the_nearest_pushed_parent_branch_without_a_pr(self):
        git(self.repo, "checkout", "-q", "-b", "feat/parent")
        commit(self.repo, "p.txt", "p\n", "feat: parent")
        git(self.repo, "push", "-q", "origin", "feat/parent")
        git(self.repo, "checkout", "-q", "-b", "feat/child")
        commit(self.repo, "c.txt", "c\n", "feat: child")

        result = run(self.repo)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Base: origin/feat/parent (stacked on a pushed branch with no PR)", result.stdout)

    def test_skips_a_parent_already_merged_into_main(self):
        git(self.repo, "checkout", "-q", "-b", "feat/old")
        commit(self.repo, "o.txt", "o\n", "feat: old")
        git(self.repo, "push", "-q", "origin", "feat/old")
        git(self.repo, "checkout", "-q", "main")
        git(self.repo, "merge", "-q", "--ff-only", "feat/old")
        git(self.repo, "push", "-q", "origin", "main")
        git(self.repo, "checkout", "-q", "-b", "feat/new")
        commit(self.repo, "n.txt", "n\n", "feat: new")

        result = run(self.repo)

        self.assertIn("Base: origin/main (default)", result.stdout, result.stderr)

    def test_reports_behind_count_conflicts_and_shared_files(self):
        git(self.repo, "checkout", "-q", "-b", "feat/x")
        commit(self.repo, "shared.txt", "branch\n", "feat: x")
        git(self.repo, "checkout", "-q", "main")
        commit(self.repo, "shared.txt", "main\n", "chore: main side")
        git(self.repo, "push", "-q", "origin", "main")
        git(self.repo, "checkout", "-q", "feat/x")

        result = run(self.repo)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(
            "Behind base: 1 commits, conflicts: shared.txt, shared files: shared.txt",
            result.stdout,
        )

    def test_named_base_and_repo_template(self):
        git(self.repo, "checkout", "-q", "-b", "feat/t")
        commit(self.repo, ".github/PULL_REQUEST_TEMPLATE.md", "## Summary\n", "docs: template")

        result = run(self.repo, "--base", "main")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Base: main (named)", result.stdout)
        self.assertIn("Template: .github/PULL_REQUEST_TEMPLATE.md", result.stdout)

    def test_unknown_named_base_exits_two(self):
        result = run(self.repo, "--base", "no-such-branch")

        self.assertEqual(result.returncode, 2)
        self.assertIn("no-such-branch", result.stderr)


class PrSkillUsesGatherTest(unittest.TestCase):
    def test_skill_runs_gather_before_detecting_the_base_by_hand(self):
        text = SKILL.read_text(encoding="utf-8")
        self.assertIn("scripts/gather.py", text)
        self.assertLess(text.index("scripts/gather.py"), text.index("**Detect the base branch.**"))


if __name__ == "__main__":
    unittest.main()
