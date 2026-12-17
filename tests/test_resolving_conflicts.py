from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/dev/resolving-conflicts/SKILL.md"


class ResolvingConflictsContractTest(unittest.TestCase):
    def setUp(self):
        self.text = SKILL.read_text(encoding="utf-8")

    def test_frontmatter_name_matches_folder(self):
        self.assertIn('name: "resolving-conflicts"', self.text)

    def test_hands_off_git_writes_to_the_user(self):
        self.assertIn("Stop before staging", self.text)
        self.assertIn("Never run `gh stack push`", self.text)

    def test_deleted_symbol_is_checked_at_every_stop(self):
        # Observation 0101: a deletion on one side breaks a clean-merged caller.
        self.assertIn("git grep -n <symbol> <sha>", self.text)
        self.assertIn("typecheck at every stop", self.text)

    def test_plain_git_fallback_checks_ancestry_first(self):
        # Observation 0101: gh stack rebase fails on a merged, deleted branch.
        self.assertIn("git rebase --update-refs --onto <new parent> <old base commit>", self.text)
        self.assertIn("git merge-base --is-ancestor <branch> <top>", self.text)
        self.assertLess(
            self.text.index("--is-ancestor <branch> <top>"),
            self.text.index("Rebase that branch onto its parent first"),
        )

    def test_gh_stack_modify_needs_a_terminal(self):
        # Observation 0102: the ! prefix has no TTY.
        self.assertIn("modify requires an interactive terminal", self.text)


if __name__ == "__main__":
    unittest.main()
