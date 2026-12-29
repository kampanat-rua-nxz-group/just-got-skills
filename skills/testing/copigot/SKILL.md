---
name: "copigot"
description: Use when reviewing or auditing Playwright and TypeScript automation specs, tests, services, models, helpers, or utilities, including pre-PR checks and the /copigot trigger.
argument-hint: "[file-or-folder path]"
---

# copigot — Playwright automation review

Review Playwright + TypeScript automation in read-only mode. Discover the repo's conventions, then apply the ten-area checklist: layout, tagging/test-management, schema validation, code quality, linting, naming, duplication, function complexity, race-prone shared test data, and deletion and depth. Return severity-tagged findings with file:line citations and TypeScript fix snippets.

This skill reviews existing automation code; generating test scaffolding, running tests, and checking CI output are outside its scope.

## Workflow

### Step 1 — Resolve the target

Accept **any** file or folder path the user passes — do not require it to match a particular repo structure. Accepted forms:
- A file path: a spec, test, service, model, helper, or utility, wherever it lives in the repo
- A folder: any directory containing automation code
- A diff description: `"the new sweep transaction spec"`
- No args: ask the user "Which file or folder should copigot review?"

> **Recommended layout (not required):** the ideal spec path is
> `testCases/<domain>/<feature>/<feature>.business.spec.ts`. If the target follows
> a clearly different layout, review it as-is and — only if relevant — note the
> deviation under checklist #1 (layout & structure). Never refuse a path for not
> matching this shape.

Then, from the repo root, run `python3 <skill-dir>/scripts/discover.py <target>`, where `<skill-dir>` is the folder of this file. It prints the config files, QA rule files, lint and test scripts, test and schema dependencies, the target's spec count and `@tag` counts, and each local branch stacked above HEAD that changes the target. That output is the discovery CHECKLIST.md asks for; read a file it names only when a finding needs its content. When a `stacked above:` line names a file, review that file as it is on HEAD and say a newer version exists on that branch, so the report does not flag drift that branch already fixes. When a `behind parent:` line names a file, put one line at the top of the report saying HEAD is behind that branch, and mark each finding in those files "possibly fixed on <branch> <tip>".

### Step 2 — Select the reviewer or inline fallback

If the environment can invoke the dedicated reviewer `automation-qa-reviewer`, delegate the review with the working directory, repo name, resolved target, and a self-contained prompt:

```
Review <target> in this repo.

Read <absolute path to this skill>/CHECKLIST.md first and apply its contract over your built-in copy
where they differ; the bundled file is the current version.
Discover the repo's conventions first, then apply the full ten-area checklist. Return one
markdown report: an Act on list, severity sections (MUST FIX / SHOULD FIX / IGNORE)
and a Dismissed list.
Include file:line citations and TypeScript fix snippets. Do not write or edit any files.

Discovery output (from scripts/discover.py):
<paste the Step 1 output>

Decision record: <paths of the project's decisions/ and earlier reviews/ notes, or "none">
Before suggesting a change to config, project dependencies or test isolation, read these.
When a decision or an earlier fix put the code there, report the trade-off under Dismissed
or as a question, never as an Act on fix.
```

Fill in the absolute path of the directory holding this `SKILL.md`. For the decision record, use the vault folder the workspace instructions map this repo to; list its `decisions/` and `reviews/` notes, or write "none" when there is no mapping. An installed agent is a copy and can lag the checklist; the prompt keeps the review on the current contract.

If the dedicated reviewer is unavailable, run the inline fallback yourself in read-only mode. Read [CHECKLIST.md](CHECKLIST.md), bundled next to this skill, for discovery, all ten checklist areas, severity definitions, and the report format. Use available file-reading and file-search capabilities to inspect the repo's configuration and test layout, then apply the full contract.

In either branch, include the repo's QA rules (e.g. a `.qa-rules/` file or `CLAUDE.md` testing section) when present. Review the named target, include file:line citations for every finding and TypeScript fix snippets for MUST FIX findings, and suppress empty severity sections.

### Step 3 — Relay the report

Before relaying, grep the decision record for the files named in each MUST FIX finding. Save the reviewer's report verbatim to a Markdown file in the session's temp folder, outside the repo. Then reply with a short version, in this order:

1. The verdict in one sentence, with the count per severity.
2. Each MUST FIX, then each SHOULD FIX, once: the problem, what it causes and the fix, in plain words, ending with one `file:line`. Start with the problem, not the path. Follow the order of the report's Act on list, and do not print that list as well.
3. Each IGNORE finding in one line.
4. The number of dismissed candidates.
5. Each decision-record hit: the finding and the note's path, since the finding may undo a recorded decision.
6. A link to the full report, which holds the code snippets and the dismissed list.

Include every finding, and keep its severity as the reviewer set it.

If the report is empty ("no findings"), confirm the full checklist ran and say so explicitly rather than just "looks good."

### Step 4 — Offer next action

After the report, offer one of:
- "Apply the MUST FIX findings?" → hand off to the user or a dev agent. Before a fix removes or renames a helper, a key or an export, check the branches above: `git grep -n <name> <branch>` for each `stacked above:` branch. A hit means the fix breaks that branch; say so and leave the change for the top of the stack.
- "Review another file?" → loop back to Step 1
- "Open a PR?" → remind the user that git ops are theirs to run

## Conditional setup: Claude Code

When using Claude Code, the dedicated reviewer can be installed by copying `agents/automation-qa-reviewer.md` from this repo into `~/.claude/agents/` (global) or `<project>/.claude/agents/`. If installed, invoke the `Agent` tool with `subagent_type: "automation-qa-reviewer"` and the Step 2 prompt. Without that agent or invocation capability, use the inline fallback.
