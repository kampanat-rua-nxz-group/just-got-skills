from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/dev/gcm/SKILL.md"
CHECK = ROOT / "skills/dev/gcm/scripts/check_message.py"
SCOPE = ROOT / "skills/dev/gcm/scripts/scope_check.py"

# Fixture values are built at runtime so no literal credential sits in the source.
KEY_NAME = "tok" + "en"
FAKE_VALUE = "q7" * 8
LONG_DIGITS = "4" + "1" * 15


def check(*paragraphs: str, stdin: str | None = None):
    return subprocess.run(
        [sys.executable, str(CHECK), *paragraphs],
        input=stdin, capture_output=True, text=True, check=False,
    )


class CheckMessageTest(unittest.TestCase):
    def test_valid_header_and_body_pass(self):
        result = check("fix(auth): stop crash on missing card id", "- guard missing debCardId")

        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("ok", result.stdout)

    def test_breaking_bang_is_allowed(self):
        self.assertEqual(check("feat(api)!: drop v1 route").returncode, 0)

    def test_reports_each_broken_rule(self):
        cases = {
            "feature: add x": "type 'feature' is not one of",
            "Fix: add x": "type 'Fix' is not one of",
            "fix: Add x": "subject starts with an uppercase letter",
            "fix: add x.": "subject ends with a period",
            "fix:": "header is not 'type(scope): subject'",
            "fix: " + "a" * 100: "line 1 is 105 characters",
        }
        for header, error in cases.items():
            with self.subTest(header=header):
                result = check(header)
                self.assertEqual(result.returncode, 1, result.stdout)
                self.assertIn(error, result.stdout)

    def test_long_body_line_fails_with_its_number(self):
        result = check("fix: add x", "- " + "b" * 120)

        self.assertEqual(result.returncode, 1)
        self.assertIn("line 3 is 122 characters", result.stdout)

    def test_reads_a_whole_message_from_stdin(self):
        result = check(stdin="fix: add x\nbody right after header\n")

        self.assertEqual(result.returncode, 1)
        self.assertIn("line 2 must be blank", result.stdout)


def git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), *args], capture_output=True, text=True, check=True,
    ).stdout.strip()


class SecretScanTest(unittest.TestCase):
    BASE_CONFIG = "export const timeout = 30;\nexport const apiKey = process.env.KEY;\n"

    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.repo = Path(self.tmp.name)
        git(self.repo, "init", "-q")
        git(self.repo, "config", "user.email", "t@example.com")
        git(self.repo, "config", "user.name", "t")
        self.write("config.ts", self.BASE_CONFIG)
        git(self.repo, "add", ".")
        git(self.repo, "commit", "-q", "-m", "init")

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, name: str, text: str):
        path = self.repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def scan(self):
        return subprocess.run(
            [sys.executable, str(SCOPE), "--secrets"],
            capture_output=True, text=True, check=False, cwd=self.repo,
        )

    def test_flags_added_lines_by_kind_without_echoing_the_value(self):
        self.write("config.ts", self.BASE_CONFIG + f'export const {KEY_NAME} = "{FAKE_VALUE}";\n')
        self.write("fixtures/card.json", f'{{"pan": "{LONG_DIGITS}"}}\n')

        result = self.scan()

        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("secret/PII?: config.ts:3 (key assignment)", result.stdout)
        self.assertIn("secret/PII?: fixtures/card.json:1 (long digit run)", result.stdout)
        self.assertNotIn("config.ts:2", result.stdout)
        self.assertNotIn(FAKE_VALUE, result.stdout)
        self.assertNotIn(LONG_DIGITS, result.stdout)

    def test_unchanged_secret_like_lines_are_not_reported(self):
        self.write("readme.md", "plain text\n")

        result = self.scan()

        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertNotIn("secret/PII?", result.stdout)


class GcmSkillUsesScriptsTest(unittest.TestCase):
    def test_skill_names_both_checks(self):
        text = SKILL.read_text(encoding="utf-8")
        self.assertIn("scripts/check_message.py", text)
        self.assertIn("--secrets", text)


if __name__ == "__main__":
    unittest.main()
