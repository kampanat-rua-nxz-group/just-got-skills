import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / "skills/testing/automate"
RUN = FOLDER / "scripts/run.py"
WORKSPACE = FOLDER / "scripts/workspace.py"


def report(expected=0, unexpected=0, flaky=0, skipped=0, errors=None, failure=None):
    """Return a Playwright JSON report with the given stats."""
    suites = []
    if failure:
        suites = [{
            "title": "refund.spec.ts",
            "specs": [{
                "title": "rejects amount below minimum",
                "file": "testCases/refund.spec.ts",
                "line": 12,
                "tests": [{"results": [{
                    "status": "failed",
                    "errors": [{"message": failure}],
                    "attachments": [{"name": "trace", "path": "test-results/x/trace.zip"}],
                }]}],
            }],
            "suites": [],
        }]
    return {
        "stats": {"expected": expected, "unexpected": unexpected,
                  "flaky": flaky, "skipped": skipped},
        "suites": suites,
        "errors": errors or [],
    }


def run_script(script: Path, *args: str, cwd: Path | None = None):
    return subprocess.run(
        [sys.executable, str(script), *args],
        capture_output=True, text=True, check=False, cwd=cwd,
    )


class RunSummaryTest(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def summarize(self, data: dict, *args: str):
        path = self.dir / "report.json"
        path.write_text(json.dumps(data), encoding="utf-8")
        return run_script(RUN, "--report", str(path), *args)

    def test_green_run_passes_with_summary_line(self):
        result = self.summarize(report(expected=5))

        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("ran 5: passed 5, failed 0, flaky 0, skipped 0", result.stdout)
        self.assertIn("PASS", result.stdout)

    def test_zero_tests_is_a_failure(self):
        result = self.summarize(report(skipped=0))

        self.assertEqual(result.returncode, 1)
        self.assertIn("FAIL: 0 tests ran", result.stdout)

    def test_failure_prints_first_error_with_location_and_trace(self):
        result = self.summarize(report(expected=19, unexpected=1, failure="expected 400, got 200"))

        self.assertEqual(result.returncode, 1)
        self.assertIn("failures 1 of 20", result.stdout)
        self.assertIn("testCases/refund.spec.ts:12 rejects amount below minimum", result.stdout)
        self.assertIn("expected 400, got 200", result.stdout)
        self.assertIn("trace: test-results/x/trace.zip", result.stdout)

    def test_break_run_that_only_skips_is_not_red(self):
        result = self.summarize(report(skipped=1), "--expect", "fail")

        self.assertEqual(result.returncode, 1)
        self.assertIn("NOT RED", result.stdout)

    def test_break_run_with_a_failure_is_red(self):
        result = self.summarize(report(unexpected=1, failure="boom"), "--expect", "fail")

        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("RED as expected", result.stdout)

    def test_flaky_counts_as_failure_when_pass_is_expected(self):
        result = self.summarize(report(expected=4, flaky=1))

        self.assertEqual(result.returncode, 1)

    def test_top_level_errors_fail_the_run(self):
        result = self.summarize(report(errors=[{"message": "Error: no tests found"}]))

        self.assertEqual(result.returncode, 1)
        self.assertIn("Error: no tests found", result.stdout)

    def test_runs_the_command_and_reads_the_json_file_it_writes(self):
        fake = self.dir / "fake_pw.py"
        fake.write_text(
            "import json, os, sys\n"
            "assert '--reporter=json' in sys.argv, sys.argv\n"
            f"data = {json.dumps(report(expected=3))!r}\n"
            "open(os.environ['PLAYWRIGHT_JSON_OUTPUT_NAME'], 'w').write(data)\n"
            "print('console noise')\n",
            encoding="utf-8",
        )

        result = run_script(RUN, "--cmd", f"{sys.executable} {fake}", "--", "spec.ts", "--retries=0")

        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("ran 3: passed 3", result.stdout)
        self.assertIn(f"command: {sys.executable} {fake} spec.ts --retries=0 --reporter=json", result.stdout)


def git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), *args], capture_output=True, text=True, check=True,
    ).stdout.strip()


class WorkspaceTest(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.repo = Path(self.tmp.name)
        git(self.repo, "init", "-q", "-b", "main")
        git(self.repo, "config", "user.email", "t@example.com")
        git(self.repo, "config", "user.name", "t")
        self.write("package.json", '{"scripts": {"test:api": "playwright test --project=api", "build": "tsc"}}\n')
        self.write("playwright.config.ts", "export default { testDir: './testCases' };\n")
        self.write("testCases/a.spec.ts", "test('a', () => {});\n")
        git(self.repo, "add", ".")
        git(self.repo, "commit", "-q", "-m", "init")

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, name: str, text: str):
        path = self.repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def test_start_reports_clean_tree_config_command_and_base(self):
        result = run_script(WORKSPACE, "start", cwd=self.repo)

        self.assertEqual(result.returncode, 0, result.stderr)
        out = result.stdout
        self.assertIn("Branch: main", out)
        self.assertIn("Working tree: clean", out)
        self.assertIn("Playwright config: playwright.config.ts (testDir ./testCases)", out)
        self.assertIn("test:api = playwright test --project=api", out)
        self.assertNotIn("build = tsc", out)
        self.assertRegex(out, r"Base: [0-9a-f]{40}")

    def test_start_lists_existing_changes(self):
        self.write("notes.md", "x\n")

        result = run_script(WORKSPACE, "start", cwd=self.repo)

        self.assertIn("Working tree: 1 changed", result.stdout)
        self.assertIn("?? notes.md", result.stdout)

    def test_finish_shows_diff_and_flags_files_outside_scope(self):
        start = run_script(WORKSPACE, "start", cwd=self.repo).stdout
        base = next(line.split()[1] for line in start.splitlines() if line.startswith("Base:"))
        self.write("testCases/b.spec.ts", "test('b', () => {});\n")
        self.write("package.json", '{"scripts": {}}\n')

        result = run_script(WORKSPACE, "finish", "--base", base, "--allow", "testCases", cwd=self.repo)

        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertRegex(result.stdout, r"Head: [0-9a-f]{40}")
        self.assertIn("testCases/b.spec.ts", result.stdout)
        self.assertIn("outside scope: package.json", result.stdout)
        self.assertNotIn("outside scope: testCases/b.spec.ts", result.stdout)
        self.assertEqual(git(self.repo, "status", "--short").count("\n"), 1)

    def test_finish_inside_scope_is_clean(self):
        start = run_script(WORKSPACE, "start", cwd=self.repo).stdout
        base = next(line.split()[1] for line in start.splitlines() if line.startswith("Base:"))
        self.write("testCases/b.spec.ts", "test('b', () => {});\n")

        result = run_script(WORKSPACE, "finish", "--base", base, "--allow", "testCases", cwd=self.repo)

        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("scope: clean", result.stdout)


class AutomateSkillUsesScriptsTest(unittest.TestCase):
    def test_entrypoint_and_playbooks_name_the_scripts(self):
        entrypoint = (FOLDER / "SKILL.md").read_text(encoding="utf-8")
        for fragment in ("scripts/workspace.py start", "scripts/workspace.py finish", "scripts/run.py"):
            self.assertIn(fragment, entrypoint)
        for name in ("api.md", "e2e.md"):
            self.assertIn("--expect fail", (FOLDER / name).read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
