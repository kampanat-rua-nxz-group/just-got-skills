from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
DRAFT_PR = ROOT / "skills/dev/pr/SKILL.md"
GCM = ROOT / "skills/dev/gcm/SKILL.md"
GCM_REFERENCE = ROOT / "skills/dev/gcm/REFERENCE.md"
JIRA_STORY_TASK = ROOT / "skills/dev/story/SKILL.md"
BUG_TICKET = ROOT / "skills/testing/defect/SKILL.md"
BUG_TICKET_REFERENCE = ROOT / "skills/testing/defect/REFERENCE.md"
TRIAGE = ROOT / "skills/testing/triage/SKILL.md"
PROBE = ROOT / "skills/testing/probe/SKILL.md"
CLINIC = ROOT / "skills/testing/clinic/SKILL.md"
SCENARIO = ROOT / "skills/testing/scenario/SKILL.md"
TEST_DESIGN = ROOT / "skills/testing/scenario/test-design.md"
AUTOMATE_PLAYBOOKS = (
    ROOT / "skills/testing/automate/api.md",
    ROOT / "skills/testing/automate/e2e.md",
)
AUTOMATE_CASES = ROOT / "skills/testing/automate/cases.md"
AUTOMATE_CHECKS = ROOT / "skills/testing/automate/checks.md"
SCENARIO_FIELDS_READ = ('"id"', '"type"', '"cases"', '"expected"', '"observed"')
USECASE_MAP = ROOT / "skills/testing/mindmap/SKILL.md"

DRAFT_PR_CONTRACT = (
    "never run `git commit`, `git add`, `git push`, or `gh pr create`",
    "## Why",
    "## Verification",
    "Base: <detected base>",
    "Head: <branch>",
    "Title",
    "Description",
    "Not verified:",
    "git log",
    "git diff",
)

DRAFT_PR_TEMPLATE_CONTRACT = (
    ".github/PULL_REQUEST_TEMPLATE.md",
    "git show <branch>:.github/PULL_REQUEST_TEMPLATE.md",
    "**repo template**",
    "**skill template**",
)

GCM_CONTRACT = (
    "git status --short",
    "git diff --staged",
    "git commit -m",
    "git add -p",
    "git diff --staged",
    "Diff may contain a secret/PII",
    "Run tests/typecheck before committing",
)

GCM_INTERACTIVE_STAGING_CONTRACT = (
    "#   hunk 1  src/auth.ts:12-28   guard undefined debCardId        → y",
    "#   hunk 2  src/auth.ts:40-44   rename local in the test helper  → n",
    "#   hunk 3  src/auth.ts:71-95   two concerns in one hunk         → s, then y n",
    "If a hunk still mixes concerns after `s`, say `e` and describe which lines to keep.",
    "# 1b. verify what got staged",
    "git diff --staged",
    "Every skipped hunk must reappear in a later numbered step",
)

BUG_TICKET_DESCRIPTION = (
    "Use when the user wants to document or file a defect from QA evidence "
    "such as text, screenshots, API responses, DevTools output, automation "
    "failures, triage results, or production monitoring."
)

BUG_TICKET_SECTIONS = (
    "Title",
    "Environment",
    "Description",
    "Steps to Reproduce",
    "Expected Result",
    "Actual Result",
    "Impact / Severity",
    "Root Cause",
    "Attachments",
    "QA Note",
)

BUG_TICKET_STOP_GUARD = (
    "Flaky / selector / test-data / stale-assertion failures are test fixes — say so and stop",
)

TRIAGE_HANDOFF_FIELDS = (
    "triage.json",
    "`category`",
    "`product_bug`",
    "`human_gate: true`",
    "`tests`",
    "`evidence`",
    "`contract`",
)

BUG_TICKET_REFERENCE_CONTRACT = (
    "FE Bug",
    "BE Bug",
    "Critical / High / Medium / Low",
    "## Quality Checklist",
)

BUG_TICKET_REFERENCE_ONLY_MATERIAL = (
    "| **Environment** | Staging / Production / Development / UAT |",
    "| **Critical** | System crash, data loss, security issue, complete feature outage blocking all users |",
    "| 1 | **Environment / Configuration** |",
    "- Write in English for two audiences:",
    "- [ ] Title is specific and includes exact component / page / endpoint tag",
)

BUG_TICKET_REFERENCE_LINKS = (
    "[Automation-sourced Bugs](REFERENCE.md#automation-sourced-bugs--triage-before-filing)",
    "[Environment Tables](REFERENCE.md#environment-tables)",
    "[Severity Selection](REFERENCE.md#severity-selection)",
    "[Issue Type Definitions](REFERENCE.md#issue-type-definitions)",
    "[Tone Contract](REFERENCE.md#tone-contract)",
    "[Quality Checklist](REFERENCE.md#quality-checklist)",
)

USECASE_REFERENCE_LINKS = (
    "[annotated example](REFERENCE.md#full-annotated-example)",
    "[operational notes](REFERENCE.md#notes)",
)

README_PRIVATE_ACCESS_CONTRACT = (
    "SKILLS_REPO=git@github.com:kampanat-rua-nxz-group/just-got-skills.git",
    "GITHUB_TOKEN=ghp_xxx npx skills add kampanat-rua-nxz-group/just-got-skills",
)


def frontmatter(path: Path) -> dict[str, str]:
    """Return scalar fields from a skill's YAML frontmatter."""
    lines = path.read_text(encoding="utf-8").splitlines()
    end = lines.index("---", 1)
    return {
        key: value.strip()
        for key, value in (
            line.split(":", 1) for line in lines[1:end] if ":" in line
        )
    }


def body(path: Path) -> str:
    """Return the Markdown body following a skill's frontmatter."""
    text = path.read_text(encoding="utf-8")
    return text.split("---", 2)[2]


def assert_contains_all(text: str, fragments: tuple[str, ...]) -> None:
    """Raise a useful assertion for each missing contract fragment."""
    for fragment in fragments:
        if fragment not in text:
            raise AssertionError(f"missing required fragment: {fragment!r}")


class DevSkillContractTest(unittest.TestCase):
    def test_draft_pr_preserves_command_contract(self):
        assert_contains_all(body(DRAFT_PR), DRAFT_PR_CONTRACT)

    def test_draft_pr_prefers_repository_pr_template(self):
        assert_contains_all(body(DRAFT_PR), DRAFT_PR_TEMPLATE_CONTRACT)

    def test_gcm_preserves_command_contract(self):
        assert_contains_all(body(GCM), GCM_CONTRACT)

    def test_gcm_interactive_staging_reference_preserves_guided_accounting(self):
        reference = GCM_REFERENCE.read_text(encoding="utf-8")

        assert_contains_all(reference, GCM_INTERACTIVE_STAGING_CONTRACT)
        prompt_order = [
            reference.index(fragment)
            for fragment in GCM_INTERACTIVE_STAGING_CONTRACT[:3]
        ]
        self.assertEqual(prompt_order, sorted(prompt_order))
        staged_verification = reference.index("# 1b. verify what got staged")
        staged_diff = reference.index("git diff --staged", staged_verification)
        commit = reference.index("git commit -m \"fix(auth): guard missing card ID\"")
        self.assertLess(staged_verification, staged_diff)
        self.assertLess(staged_diff, commit)

    def test_descriptions_are_trigger_focused_not_output_focused(self):
        for path in (DRAFT_PR, GCM):
            description = frontmatter(path)["description"]
            self.assertTrue(description.startswith("Use when"))
            self.assertIn("user asks", description)
            self.assertTrue("trigger" in description or "invokes" in description)
            self.assertNotIn("Summary + Test plan", description)
            self.assertNotIn("split-commit plan", description)
            self.assertNotIn("copy-paste text", description)


class PrTemplateAndBaseCheckTest(unittest.TestCase):
    HEADINGS = (
        "## Why", "## What changed", "## Scope", "## QA focus",
        "## Blast Radius", "## Verification", "## Links",
    )

    def test_skill_template_lists_core_and_qa_sections_in_order(self):
        entrypoint = body(DRAFT_PR)
        template = entrypoint.split("Skill-template example:", 1)[1]
        positions = [template.index(heading) for heading in self.HEADINGS]
        self.assertEqual(positions, sorted(positions))
        self.assertNotIn("## Summary", entrypoint)
        self.assertNotIn("## Test plan", entrypoint)
        assert_contains_all(entrypoint, (
            "40 lines or fewer",
            "`## Links` only when",
            "`## Verification` items",
        ))

    def test_base_check_runs_before_the_template_is_chosen(self):
        entrypoint = body(DRAFT_PR)
        assert_contains_all(entrypoint, (
            "**Check the branch against its base.**",
            "git rev-list --left-right --count",
            "git merge-tree --write-tree",
            "Behind base:",
        ))
        self.assertLess(
            entrypoint.index("git merge-tree --write-tree"),
            entrypoint.index("**Choose the body template.**"),
        )

    def test_step_references_follow_the_new_numbering(self):
        entrypoint = body(DRAFT_PR)
        assert_contains_all(entrypoint, (
            "placeholder in step 7",
            "**skill template** (step 7)",
            "template chosen in step 4",
            "step-5 command",
            "Show the draft only after step 8 is done.",
            "the state step 8 left them in",
        ))


class JiraStoryTaskContractTest(unittest.TestCase):
    REQUIRED_FIELDS = (
        "## Title",
        "## Description",
        "## Background",
        "## Business Rules",
        "## User Story / Details",
        "## Acceptance Criteria",
    )
    OPTIONAL_FIELDS = (
        "## Impact",
        "## Dependencies",
        "## Notes",
        "## Open Questions",
        "## Test Scenarios",
    )

    def setUp(self):
        self.assertTrue(JIRA_STORY_TASK.exists(), "Jira Story/Task skill is missing")

    def test_description_routes_non_defect_jira_work(self):
        description = frontmatter(JIRA_STORY_TASK)["description"]
        self.assertTrue(description.startswith("Use when"))
        self.assertIn("Jira", description)
        self.assertIn("Story", description)
        self.assertIn("Task", description)

    def test_skill_preserves_required_and_optional_field_contract(self):
        entrypoint = body(JIRA_STORY_TASK)
        assert_contains_all(entrypoint, self.REQUIRED_FIELDS)
        assert_contains_all(entrypoint, self.OPTIONAL_FIELDS)
        fields = self.REQUIRED_FIELDS + self.OPTIONAL_FIELDS
        positions = [entrypoint.index(field) for field in fields]
        self.assertEqual(positions, sorted(positions))

    def test_skill_classifies_work_and_routes_defects(self):
        entrypoint = body(JIRA_STORY_TASK)
        assert_contains_all(entrypoint, (
            "Story",
            "Task",
            "`defect`",
            "TBD",
            "copy-ready",
        ))


class BugTicketContractTest(unittest.TestCase):
    def test_description_is_a_compact_evidence_trigger(self):
        self.assertEqual(frontmatter(BUG_TICKET)["description"], BUG_TICKET_DESCRIPTION)

    def test_skill_keeps_ticket_skeleton_and_automation_stop_guard(self):
        entrypoint = body(BUG_TICKET)

        assert_contains_all(entrypoint, BUG_TICKET_SECTIONS)
        assert_contains_all(entrypoint, BUG_TICKET_STOP_GUARD)
        for fragment in BUG_TICKET_REFERENCE_ONLY_MATERIAL:
            self.assertNotIn(fragment, entrypoint)

    def test_reference_keeps_environment_severity_issue_type_tone_and_checklist(self):
        reference = BUG_TICKET_REFERENCE.read_text(encoding="utf-8")

        assert_contains_all(reference, BUG_TICKET_REFERENCE_CONTRACT)
        assert_contains_all(reference, BUG_TICKET_REFERENCE_ONLY_MATERIAL)

    def test_entrypoint_links_each_routed_reference_section(self):
        assert_contains_all(body(BUG_TICKET), BUG_TICKET_REFERENCE_LINKS)

    def test_reads_the_triage_handoff_and_still_confirms(self):
        entrypoint = body(BUG_TICKET)

        assert_contains_all(entrypoint, TRIAGE_HANDOFF_FIELDS)
        self.assertIn("confirm it through Step 0a", entrypoint)

    def test_triage_writes_every_field_defect_reads(self):
        triage = body(TRIAGE)

        for field in ("triage.json", '"category"', "product_bug", '"human_gate"', '"tests"', '"evidence"', '"contract"'):
            self.assertIn(field, triage)


class UsecaseMapContractTest(unittest.TestCase):
    DESCRIPTION = (
        "Use when the user asks for a QA use-case map, test-case mind map, "
        "scenario coverage, or validation and business-flow coverage for a "
        "feature, user story, API specification, or UI journey, and before "
        "writing any map into a mind-map tool."
    )
    BRANCHES = (
        "### 1. Validation Cases",
        "### 2. Business Scenarios (gated decision tree)",
        "### 3. Open Questions / Notes",
        "### 4. Coverage Gaps",
    )
    GATES = (
        "Service reachable?",
        "Dependencies available?",
        "Authenticated?",
        "Authorized?",
        "Business rules",
        "Resource/state",
    )
    COVERAGE_GAPS = (
        "`@TBD` / `TBD` forks",
        "`@observed` forks",
        "Skipped gates",
        "Continuation with no fail fork",
    )
    LABELS = (
        "`@mock-only`",
        "`@nondeterministic`",
        "`@manual`",
        "`@TBD`",
        "`@observed`",
    )

    def test_description_is_trigger_focused_and_runtime_neutral(self):
        description = frontmatter(USECASE_MAP)["description"]
        self.assertEqual(description, self.DESCRIPTION)
        self.assertNotIn("Markdown outline", description)
        self.assertNotIn(".xmind", description)

    def test_workflow_preserves_taxonomy_gates_and_portable_rendering(self):
        entrypoint = body(USECASE_MAP)

        positions = [entrypoint.index(branch) for branch in self.BRANCHES]
        self.assertEqual(positions, sorted(positions))
        assert_contains_all(entrypoint, self.GATES)
        assert_contains_all(entrypoint, self.COVERAGE_GAPS)
        assert_contains_all(entrypoint, self.LABELS)
        assert_contains_all(entrypoint, (
            "docs/testcases/<feature>-usecase-map.md",
            '"docs/testcases/<Feature Name>.xmind"',
            "python3 <skill-dir>/scripts/md2xmind.py",
            "Outline = source of truth.",
            "platform opener when desktop access is available",
            "report the generated path",
            "the agent",
        ))
        self.assertNotIn("Claude", entrypoint)

    def test_entrypoint_links_annotated_example_and_operational_notes(self):
        assert_contains_all(body(USECASE_MAP), USECASE_REFERENCE_LINKS)

    def test_expected_results_are_children_of_sample_input_or_data(self):
        entrypoint = body(USECASE_MAP)
        reference = (ROOT / "skills/testing/mindmap/REFERENCE.md").read_text(encoding="utf-8")
        self.assertNotIn("- → Success", entrypoint)
        self.assertNotIn("- → Success", reference)
        self.assertIn("- Balance sufficient\n            - Sample data test:", reference)
        self.assertIn("- Sample input: DELETE /ethereum/build-transfer\n        - HTTP Status 405", reference)
        self.assertIn("- Sample data test: sufficient balance for transfer\n              - HTTP Status 200", reference)

    def test_security_and_edge_cases_sit_inside_business_scenarios(self):
        entrypoint = body(USECASE_MAP)
        reference = (ROOT / "skills/testing/mindmap/REFERENCE.md").read_text(encoding="utf-8")
        self.assertNotIn("Cross-cutting", entrypoint)
        self.assertNotIn("Cross-cutting", reference)
        self.assertIn("**Security and edge cases sit in the tree.**", entrypoint)
        business = reference.split("## Full Annotated Example")[1]
        business = business.split("## Business Scenarios")[1].split("## Open Questions / Notes")[0]
        self.assertIn("injection in address field @security", business)
        self.assertIn("Concurrent identical broadcasts @edge", business)

    def test_outline_highlights_scenario_conditions_with_markdown_bold(self):
        entrypoint = body(USECASE_MAP)
        reference = (ROOT / "skills/testing/mindmap/REFERENCE.md").read_text(encoding="utf-8")
        self.assertIn("`**text**` → highlight a scenario condition", entrypoint)
        self.assertIn("- **Insufficient balance**", reference)
        self.assertNotIn("[!]", entrypoint)
        self.assertNotIn("[!]", reference)


class CopigotContractTest(unittest.TestCase):
    SKILL = ROOT / "skills/testing/copigot/SKILL.md"
    CHECKLIST = ROOT / "skills/testing/copigot/CHECKLIST.md"
    REVIEWER = ROOT / "agents/automation-qa-reviewer.md"
    SHARED_START = "<!-- BEGIN SHARED REVIEW CONTRACT -->"
    SHARED_END = "<!-- END SHARED REVIEW CONTRACT -->"
    CHECKS = tuple(f"### {number}." for number in range(1, 11))
    SEVERITIES = ("MUST FIX", "SHOULD FIX", "IGNORE")
    OLD_SEVERITIES = ("CRITICAL", "HIGH", "MEDIUM", "LOW", "NIT")

    def shared_contract(self, path: Path) -> str:
        text = path.read_text(encoding="utf-8")
        self.assertEqual(text.count(self.SHARED_START), 1, path)
        self.assertEqual(text.count(self.SHARED_END), 1, path)
        start = text.index(self.SHARED_START) + len(self.SHARED_START)
        end = text.index(self.SHARED_END)
        self.assertLess(start, end, path)
        return text[start:end]

    def test_reviewer_and_fallback_contracts_are_exactly_equal(self):
        self.assertEqual(
            self.shared_contract(self.CHECKLIST),
            self.shared_contract(self.REVIEWER),
        )

    def test_shared_contract_retains_all_checks_and_report(self):
        for path in (self.CHECKLIST, self.REVIEWER):
            with self.subTest(path=path):
                contract = self.shared_contract(path)
                self.assertEqual(
                    tuple(
                        " ".join(line.split()[:2])
                        for line in contract.splitlines()
                        if line.startswith("### ") and line[4:5].isdigit()
                    ),
                    self.CHECKS,
                )
                assert_contains_all(contract, (
                    "## Discovery before review", "## Severity definitions",
                    "## Output format", "[checklist #N]", "**<file>:<line>**",
                    "```ts", "Omit any severity section that has no findings.",
                ))
                for severity in self.SEVERITIES:
                    assert_contains_all(contract, (
                        f"| **{severity}** |", f"### {severity}",
                    ))

    def test_findings_use_fix_levels_not_five_severities(self):
        for path in (self.CHECKLIST, self.REVIEWER, self.SKILL):
            with self.subTest(path=path):
                text = path.read_text(encoding="utf-8")
                for old in self.OLD_SEVERITIES:
                    self.assertNotRegex(text, rf"\b{old}\b")

    def test_layout_check_flags_misplaced_shared_code_and_long_folders(self):
        for path in (self.CHECKLIST, self.REVIEWER):
            with self.subTest(path=path):
                contract = self.shared_contract(path)
                section = contract.split("### 1.", 1)[1].split("### 2.", 1)[0]
                assert_contains_all(section, (
                    "**Shared code in a feature folder**",
                    "the lowest folder that holds all of its users",
                    "**Folder with 10 or more endpoints**",
                    "subfolders by business area",
                    "in its own change",
                    "**Rule docs that no longer match the code**",
                ))

    def test_readability_check_flags_over_extraction_in_specs(self):
        for path in (self.CHECKLIST, self.REVIEWER):
            with self.subTest(path=path):
                contract = self.shared_contract(path)
                section = contract.split("### 8.", 1)[1].split("### 9.", 1)[0]
                assert_contains_all(section, (
                    "**Hard-to-read specs**",
                    "read each test top to bottom",
                    "a wrapper whose body is one call or one `test.step`",
                    "one `test` per case",
                    "a `build...` method in the service",
                ))

    def test_deletion_and_depth_check_flags_removable_code_and_hidden_contracts(self):
        for path in (self.CHECKLIST, self.REVIEWER):
            with self.subTest(path=path):
                contract = self.shared_contract(path)
                section = contract.split("### 10.", 1)[1].split("## Severity definitions", 1)[0]
                assert_contains_all(section, (
                    "**Deletion opportunity.**",
                    "what to delete and what replaces it",
                    "**Depth.**",
                    "More than two layers, or a layer with one caller",
                    "**File crossing 1000 lines.**",
                    "**Mock without a reason.**",
                    "hides the contract",
                ))

    def test_delegation_prompt_points_the_agent_at_the_bundled_checklist(self):
        # 0095: an installed agent copy drifts; the prompt must name the current source.
        text = self.SKILL.read_text(encoding="utf-8")
        step2 = text.split("### Step 2", 1)[1].split("### Step 3", 1)[0]
        prompt = step2.split("```", 2)[1]
        assert_contains_all(prompt, ("<absolute path to this skill>/CHECKLIST.md", "over your built-in copy"))

    def test_report_leads_with_act_on_and_ends_with_dismissed(self):
        for path in (self.CHECKLIST, self.REVIEWER):
            with self.subTest(path=path):
                report = self.shared_contract(path).split("## Output format", 1)[1]
                assert_contains_all(report, (
                    "at most five", "### Act on", "### Dismissed",
                    "one line of why",
                ))
                order = [report.index(heading) for heading in (
                    "**Summary:**", "### Act on", "### MUST FIX",
                    "### SHOULD FIX", "### IGNORE", "### Dismissed",
                )]
                self.assertEqual(order, sorted(order))

    def test_description_is_trigger_focused(self):
        self.assertEqual(frontmatter(self.SKILL)["description"], (
            "Use when reviewing or auditing Playwright and TypeScript automation "
            "specs, tests, services, models, helpers, or utilities, including "
            "pre-PR checks and the /copigot trigger."
        ))

    def test_entrypoint_retains_ten_areas_and_both_review_branches(self):
        entrypoint = body(self.SKILL)
        self.assertNotIn("nine", entrypoint)
        assert_contains_all(entrypoint, (
            "ten-area checklist", "deletion and depth",
            "dedicated reviewer", "inline fallback",
            "automation-qa-reviewer", "CHECKLIST.md", "read-only",
            "verbatim", "no findings", "Apply the MUST FIX findings?",
            "Review another file?", "Open a PR?",
        ))
        self.assertEqual(entrypoint.count("### Step "), 4)
        self.assertNotIn("8-point", entrypoint)

    def test_review_instructions_use_portable_file_operations(self):
        for path in (self.SKILL, self.CHECKLIST):
            with self.subTest(path=path):
                text = path.read_text(encoding="utf-8")
                for tool in ("`Glob`", "`Grep`", "`Read`"):
                    self.assertNotIn(tool, text)

    def test_claude_setup_is_conditional_and_preserves_installation_paths(self):
        entrypoint = body(self.SKILL)
        setup_heading = "## Conditional setup: Claude Code"
        self.assertIn(setup_heading, entrypoint)
        portable, setup = entrypoint.split(setup_heading, 1)
        self.assertNotIn("`Agent`", portable)
        assert_contains_all(setup, (
            "agents/automation-qa-reviewer.md", "~/.claude/agents/",
            "<project>/.claude/agents/", "`Agent`",
            'subagent_type: "automation-qa-reviewer"',
        ))


class ScenarioTestDesignContractTest(unittest.TestCase):
    SKILL = ROOT / "skills/testing/scenario/SKILL.md"
    PLAYBOOK = ROOT / "skills/testing/scenario/test-design.md"

    def test_entrypoint_points_test_case_work_at_the_playbook(self):
        entrypoint = body(self.SKILL)
        self.assertIn("](test-design.md)", entrypoint)
        self.assertIn("become test cases", entrypoint)

    def test_playbook_pins_source_dates_before_reading(self):
        text = self.PLAYBOOK.read_text(encoding="utf-8")
        assert_contains_all(text, (
            "Pin the sources.", "last-updated date",
            "newer than the local copy",
        ))

    def test_playbook_dedupes_against_existing_coverage(self):
        text = self.PLAYBOOK.read_text(encoding="utf-8")
        assert_contains_all(text, (
            "Read the existing coverage.",
            "Dedupe against step 2.", "name that case", "equivalence class",
        ))
        steps = [text.index(step) for step in (
            "Pin the sources.", "Read the existing coverage.",
            "Dedupe against step 2.",
        )]
        self.assertEqual(steps, sorted(steps))

    def test_playbook_keeps_skips_visible_and_reports_dropped_duplicates(self):
        text = self.PLAYBOOK.read_text(encoding="utf-8")
        self.assertIn("`skip: <reason>`", text)
        reply = text.split("**Reply:**", 1)[1]
        assert_contains_all(reply, (
            "dropped as duplicates with the existing case ID",
            "every `skip:` line",
        ))


class AutomateContractTest(unittest.TestCase):
    FOLDER = ROOT / "skills/testing/automate"
    SKILL = FOLDER / "SKILL.md"
    PLAYBOOKS = ("api.md", "e2e.md", "flaky.md")

    def playbook(self, name: str) -> str:
        return (self.FOLDER / name).read_text(encoding="utf-8")

    def test_description_is_trigger_focused(self):
        description = frontmatter(self.SKILL)["description"]
        self.assertTrue(description.startswith("Use when"))
        assert_contains_all(description, ("Playwright", "flaky", "/automate"))

    def test_router_links_every_playbook_and_keeps_skipped_steps_visible(self):
        entrypoint = body(self.SKILL)
        for name in self.PLAYBOOKS:
            self.assertIn(f"]({name})", entrypoint)
        assert_contains_all(entrypoint, (
            "Copy every step of the playbook into the session's task list",
            "`skip: <reason>`",
            "## Start (every playbook)",
            "## Finish (every playbook)",
            "invoke `copigot`", "invoke `gcm`",
            "A run that executed 0 tests is a failure.",
            "`@observed`",
        ))

    def test_writing_playbooks_search_first_break_the_test_and_repeat_it(self):
        for name in ("api.md", "e2e.md"):
            with self.subTest(playbook=name):
                text = self.playbook(name)
                assert_contains_all(text, (
                    "Search before you create.",
                    "Break it.",
                    "--repeat-each=5 --retries=0",
                    "Run Start", "Run Finish",
                ))
                steps = [text.index(step) for step in (
                    "Search before you create.", "Break it.", "--repeat-each=5",
                )]
                self.assertEqual(steps, sorted(steps))

    def test_cases_are_selected_with_success_first_and_deduplicated(self):
        text = AUTOMATE_CASES.read_text(encoding="utf-8")
        assert_contains_all(text, (
            "## Select", "## Deduplicate", "## Record",
            "at least one success case",
            "resolved request",
            '`"Bearer "`',
        ))

    def test_checks_cover_every_expected_claim_and_the_saved_data(self):
        text = AUTOMATE_CHECKS.read_text(encoding="utf-8")
        assert_contains_all(text, (
            "each claim in the case's `expected` and in its scenario",
            "A status code alone is never enough",
            "Read the data back",
            "would still pass",
        ))

    def test_path_defaults_may_be_added_but_no_secret(self):
        entrypoint = body(self.SKILL)
        assert_contains_all(entrypoint, ("`.env.defaults`", "<NAME>_PATH", "Never add a secret"))

    def test_flaky_playbook_fixes_the_cause_not_the_timing(self):
        text = self.playbook("flaky.md")
        assert_contains_all(text, (
            "A retry or a longer timeout is not a fix.",
            "--repeat-each=20 --retries=0",
            "invoke `defect`",
            "Run Start", "Run Finish",
        ))

    def test_every_playbook_ends_with_a_reply_that_reports_skips(self):
        for name in self.PLAYBOOKS:
            with self.subTest(playbook=name):
                reply = self.playbook(name).split("**Reply:**", 1)[1]
                self.assertIn("every `skip:` line", reply)


class ImpactContractTest(unittest.TestCase):
    SKILL = ROOT / "skills/testing/impact/SKILL.md"

    def test_description_is_trigger_focused(self):
        description = frontmatter(self.SKILL)["description"]
        self.assertTrue(description.startswith("Use when"))
        self.assertIn("/impact", description)

    def test_entrypoint_proves_the_safety_fact_and_stays_read_only(self):
        entrypoint = body(self.SKILL)
        assert_contains_all(entrypoint, (
            "## Evidence levels",
            "**Asserted**", "**Cited**", "**Reasoned**", "**Run**", "**Reproduced**",
            "**Name the safety fact.**",
            "**Prove the safety fact.**",
            "Never invent a caller or an API.",
            "read-only toward the project",
            "`unproven`",
            "**Cleared**",
            "**Regression checks**",
            "**Not checked**",
        ))


class GroomingContractTest(unittest.TestCase):
    SKILL = ROOT / "skills/testing/grooming/SKILL.md"

    def test_description_is_trigger_focused(self):
        description = frontmatter(self.SKILL)["description"]
        self.assertTrue(description.startswith("Use when"))
        self.assertIn("/grooming", description)

    def test_brief_covers_task_and_design_and_stays_read_only(self):
        assert_contains_all(body(self.SKILL), (
            "Read-only: edit no file, ticket, or design.",
            "**Task**", "**How it works**", "**Design decisions**",
            "**Task against design**", "**Unclear spots**", "**Not read**",
        ))

    def test_waits_for_the_user_before_questions(self):
        assert_contains_all(body(self.SKILL), (
            "invoke `questions`",
            "Do not start it before the user answers.",
        ))


class QuestionsContractTest(unittest.TestCase):
    SKILL = ROOT / "skills/testing/questions/SKILL.md"

    def test_description_is_trigger_focused(self):
        description = frontmatter(self.SKILL)["description"]
        self.assertTrue(description.startswith("Use when"))
        self.assertIn("/questions", description)

    def test_entrypoint_keeps_minimum_pinpoint_and_ranking(self):
        entrypoint = body(self.SKILL)
        assert_contains_all(entrypoint, (
            "Return at least two questions, and aim for three or more.",
            "Never pad the list.",
            "**Check before you keep a question.**",
            "**Where:**", "**Quote:**", "**Why it matters:**", "**Options:**", "**Ask:**",
            "**Checked and complete**",
            "**Not reviewed**",
        ))
        ranks = ("**Blocking**", "**Important**", "**Minor**")
        positions = [entrypoint.index(rank) for rank in ranks]
        self.assertEqual(positions, sorted(positions))

    def test_requires_a_grooming_brief_before_the_review(self):
        entrypoint = body(self.SKILL)
        assert_contains_all(entrypoint, (
            "**Check for the grooming brief.**",
            "invoke `grooming`",
            "**Unclear spots**",
        ))
        self.assertLess(
            entrypoint.index("**Check for the grooming brief.**"),
            entrypoint.index("**Read every supplied document in full**"),
        )

    def test_every_highlight_links_to_its_question(self):
        assert_contains_all(body(self.SKILL), (
            "==1 to 500 characters== [[#^<topic>-q3\\|Q3]]",
            "**Link every highlight to its question.**",
            "every highlight has a link",
        ))

    def test_notes_are_always_updated(self):
        entrypoint = body(self.SKILL)
        assert_contains_all(entrypoint, (
            "**Update the notes on every run.**",
            "**On a later run, update the marks already there.**",
        ))
        self.assertNotIn("when the user asks for chat only", entrypoint)


class RepositoryContractTest(unittest.TestCase):
    README = ROOT / "README.md"
    SKILL_LINKS = (
        "[copigot](./skills/testing/copigot/SKILL.md)",
        "[mindmap](./skills/testing/mindmap/SKILL.md)",
        "[defect](./skills/testing/defect/SKILL.md)",
        "[gcm](./skills/dev/gcm/SKILL.md)",
        "[pr](./skills/dev/pr/SKILL.md)",
        "[story](./skills/dev/story/SKILL.md)",
        "[impact](./skills/testing/impact/SKILL.md)",
        "[probe](./skills/testing/probe/SKILL.md)",
        "[grooming](./skills/testing/grooming/SKILL.md)",
        "[questions](./skills/testing/questions/SKILL.md)",
        "[automate](./skills/testing/automate/SKILL.md)",
    )

    def test_readme_documents_catalog_installation_and_validation(self):
        readme = self.README.read_text(encoding="utf-8")
        reference = readme.split("## Reference", 1)[1]
        assert_contains_all(reference, self.SKILL_LINKS)
        assert_contains_all(readme, (
            "python3 scripts/validate_skills.py .",
            "python3 -m unittest discover -s tests -v",
            "Private repo.",
            "cp agents/automation-qa-reviewer.md ~/.claude/agents/",
            "ln -s ~/just-got-skills/skills/testing/automate",
            *README_PRIVATE_ACCESS_CONTRACT,
        ))


if __name__ == "__main__":
    unittest.main()


class ScenarioHandoffContractTest(unittest.TestCase):
    def test_test_design_writes_every_field_the_next_stations_read(self):
        design = TEST_DESIGN.read_text(encoding="utf-8")

        self.assertIn("scenarios.json", design)
        for field in SCENARIO_FIELDS_READ:
            self.assertIn(field, design)

    def test_automate_reads_the_file_and_keeps_case_ids_out_of_the_specs(self):
        for playbook in AUTOMATE_PLAYBOOKS:
            text = playbook.read_text(encoding="utf-8")
            with self.subTest(playbook=playbook.name):
                assert_contains_all(text, (
                    "](cases.md)", "](checks.md)",
                    "one `test()` per case" if playbook.name == "api.md" else "one case in `scenarios.json`",
                ))
                self.assertNotIn("type: 'case'", text)
        assert_contains_all(AUTOMATE_CASES.read_text(encoding="utf-8"), (
            "scenarios.json", "not `explicit`", "`observed: true`",
            "`<feature>-coverage.json`", "Case IDs stay out of the specs",
        ))

    def test_later_stations_find_tests_through_the_coverage_file(self):
        for path in (TRIAGE, CLINIC, TEST_DESIGN):
            with self.subTest(path=path.name, folder=path.parent.name):
                text = path.read_text(encoding="utf-8")
                self.assertIn("-coverage.json", text)
                self.assertNotIn("`case` annotation", text)
                self.assertNotIn("type: 'case'", text)


class MindmapStationContractTest(unittest.TestCase):
    def test_scenario_hands_off_to_mindmap_before_automate(self):
        design = TEST_DESIGN.read_text(encoding="utf-8")
        handoff = design.split("8. Hand off.", 1)[1].split("\n", 1)[0]

        self.assertLess(handoff.index("[scenario file](#scenario-file)"), handoff.index("invoke `mindmap`"))
        self.assertLess(handoff.index("invoke `mindmap`"), handoff.index("invoke `automate`"))
        self.assertIn("After the user approves the map", handoff)

    def test_mindmap_draws_cases_from_the_scenario_file(self):
        section = body(USECASE_MAP).split("## From a scenario file", 1)[1].split("\n## ", 1)[0]

        assert_contains_all(section, (
            "`scenarios.json` stays the source of truth",
            "`@<case id>`",
            "every case `id` appears exactly once",
            "invoke `scenario`",
            "Do not start it before the user approves the map.",
        ))

    def test_clinic_places_the_map_between_test_design_and_automation(self):
        entrypoint = body(CLINIC)
        rows = [entrypoint.index(f"| {name} — ") for name in ("Test design", "Mind map", "Automation")]

        self.assertEqual(rows, sorted(rows))
        assert_contains_all(entrypoint, (
            "`<feature>-usecase-map.md`",
            "**Mind map:**",
            "older than `scenarios.json`",
        ))


class ClinicContractTest(unittest.TestCase):
    def test_clinic_stays_read_only(self):
        entrypoint = body(CLINIC)

        self.assertIn(
            "Read-only: do not run a station, edit a file, commit, push, or open a pull request.",
            entrypoint,
        )
        self.assertIn("A gate is passed only when the user says so in this conversation.", entrypoint)

    def test_clinic_reads_the_files_each_station_writes(self):
        entrypoint = body(CLINIC)

        assert_contains_all(entrypoint, (
            "scenarios.json",
            "`observed: true`",
            "`<feature>-coverage.json`",
            "triage.json",
            "`human_gate: true`",
        ))

    def test_gate_one_waits_for_the_user_and_lists_inferred_scenarios(self):
        assert_contains_all(body(CLINIC), (
            "**Gate 1** waits until the user approves the scenario file in this conversation",
            "any scenario that is `inferred` or `tbd`",
        ))

    def test_stations_without_a_file_are_unknown(self):
        assert_contains_all(body(CLINIC), (
            "Spec review and Defect answer in chat and leave no file.",
            "`unknown (leaves no file)`",
        ))

    def test_uncommitted_changes_make_a_report_stale(self):
        assert_contains_all(body(CLINIC), (
            "changed after it, committed or not",
            "-newer <report>",
            "`git status --porcelain`",
        ))


class DefectSourceContractTest(unittest.TestCase):
    def test_defect_cites_the_source_that_owns_the_expected_result(self):
        assert_contains_all(body(BUG_TICKET), (
            "find the source that owns the expected behavior",
            "the requirement or the product owner's confirmation. Do not require an API contract for it",
            "the endpoint's API contract",
            "follow its scenario's `sources`",
            "the expected result is `TBD` with its owner",
        ))


class ConfirmedAnswerContractTest(unittest.TestCase):
    def test_scenario_owns_recording_a_confirmed_answer(self):
        self.assertIn("(test-design.md#record-a-confirmed-answer)", body(SCENARIO))
        design = TEST_DESIGN.read_text(encoding="utf-8")
        section = design.split("## Record a confirmed answer", 1)[1].split("\n## ", 1)[0]

        assert_contains_all(section, (
            "A business value needs the product owner or a requirement.",
            "kind `confirmation`",
            "`observed` to `false`",
            "Recording an answer does not pass Gate 1",
        ))

    def test_probe_and_clinic_route_answers_to_scenario(self):
        for path in (PROBE, CLINIC):
            with self.subTest(skill=path.parent.name):
                self.assertIn("invoke `scenario` to record the answer", body(path))
        self.assertIn("`observed` to `true`", body(PROBE))


class TriageFileLocationContractTest(unittest.TestCase):
    def test_triage_file_stays_out_of_the_playwright_output_folder(self):
        assert_contains_all(body(TRIAGE), (
            "Write `triage.json` beside the `scenarios.json` file",
            "Never write it inside Playwright's `outputDir`",
        ))

    def test_readers_look_where_triage_writes(self):
        self.assertIn("beside `scenarios.json` or in `docs/testcases/`", body(BUG_TICKET))
        self.assertIn("read the `triage.json` beside `scenarios.json`", body(CLINIC))

    def test_defect_rerun_keeps_the_triaged_evidence(self):
        self.assertIn("`--output=<scratch folder> --reporter=line`", body(BUG_TICKET))


class ExpectedResultSourceContractTest(unittest.TestCase):
    def test_scenario_requires_a_requirement_for_business_values(self):
        entrypoint = body(SCENARIO)

        assert_contains_all(entrypoint, (
            "A business value",
            "needs a requirement or the product owner's confirmation",
            "a technical design alone does not settle it",
        ))

    def test_scenario_file_records_basis_and_source_kind(self):
        design = TEST_DESIGN.read_text(encoding="utf-8")

        assert_contains_all(design, (
            '"basis": "business | technical"',
            '"kind": "requirement | design | confirmation | current-behavior"',
            "A scenario with `basis: business` is `explicit` only when",
        ))

    def test_behavior_preserving_work_uses_current_behavior(self):
        design = TEST_DESIGN.read_text(encoding="utf-8")

        self.assertIn('"work": "behavior-change | behavior-preserving"', design)
        self.assertIn("capture each value from the version before the change", design)
        self.assertIn("current behavior is its contract, business values included", body(SCENARIO))
        for path in (CLINIC, PROBE, ROOT / "skills/testing/automate/SKILL.md"):
            with self.subTest(skill=path.parent.name):
                self.assertIn("`work: behavior-preserving`", body(path))

    def test_clinic_holds_gate_one_for_unsourced_business_values(self):
        self.assertIn("`basis: business` with no source of kind `requirement` or `confirmation`", body(CLINIC))


class CaseDesignContractTest(unittest.TestCase):
    def test_scenario_file_separates_scenarios_from_cases(self):
        design = TEST_DESIGN.read_text(encoding="utf-8")

        assert_contains_all(design, (
            "a **scenario** says what to test",
            "its **cases** say how",
            '"cases": [',
            '"technique": "equivalence | boundary | state | decision | role | error"',
            "A case is ready to automate only when",
        ))

    def test_case_design_never_fills_gaps_with_assumptions(self):
        design = TEST_DESIGN.read_text(encoding="utf-8")

        assert_contains_all(design, (
            "## Case design",
            "never fill it with an assumption",
            "a case at the limit, just below, and just above",
            "every key input has at least one negative case",
        ))

