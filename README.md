# Just Got Skills

Agent skills for compatible runtimes, including [Claude Code](https://claude.com/claude-code) — QA-lead tooling by Got.Kampanat for everyday QA life.

## Layout

Skills live under `skills/`, grouped by use:

- `testing/` — QA craft: spec review, test design, defect reporting
- `dev/` — everyday dev workflow

Each skill is its own directory containing a `SKILL.md` (YAML frontmatter — `name` and `description`) plus any bundled scripts or reference files.

## Install

> **Private repo.** The bare `owner/repo` shorthand resolves over unauthenticated HTTPS and 404s for teammates. Use the SSH git URL, or set `GITHUB_TOKEN`, so the `skills` CLI can authenticate.

### With `npx skills` (recommended)

```bash
SKILLS_REPO=git@github.com:kampanat-rua-nxz-group/just-got-skills.git
npx skills add "$SKILLS_REPO"          # interactive: pick scope + skills
npx skills add "$SKILLS_REPO" -l       # list available skills, install nothing
npx skills add "$SKILLS_REPO" --all    # all skills, all agents, no prompts
```

Over HTTPS instead: `GITHUB_TOKEN=ghp_xxx npx skills add kampanat-rua-nxz-group/just-got-skills`.

> `npx skills check` / `update` skip private-repo skills ([skills#162](https://github.com/vercel-labs/skills/issues/162)) — use the symlink route below to stay current.

### Alternative — clone + symlink (auto-updatable)

```bash
git clone git@github.com:kampanat-rua-nxz-group/just-got-skills.git ~/just-got-skills
ln -s ~/just-got-skills/skills/testing/copigot   ~/.claude/skills/copigot
ln -s ~/just-got-skills/skills/testing/grooming  ~/.claude/skills/grooming
ln -s ~/just-got-skills/skills/testing/questions ~/.claude/skills/questions
ln -s ~/just-got-skills/skills/testing/scenario  ~/.claude/skills/scenario
ln -s ~/just-got-skills/skills/testing/mindmap   ~/.claude/skills/mindmap
ln -s ~/just-got-skills/skills/testing/probe     ~/.claude/skills/probe
ln -s ~/just-got-skills/skills/testing/defect    ~/.claude/skills/defect
ln -s ~/just-got-skills/skills/testing/impact    ~/.claude/skills/impact
ln -s ~/just-got-skills/skills/testing/automate  ~/.claude/skills/automate
ln -s ~/just-got-skills/skills/testing/lean      ~/.claude/skills/lean
ln -s ~/just-got-skills/skills/testing/triage    ~/.claude/skills/triage
ln -s ~/just-got-skills/skills/testing/clinic    ~/.claude/skills/clinic
ln -s ~/just-got-skills/skills/dev/gcm           ~/.claude/skills/gcm
ln -s ~/just-got-skills/skills/dev/pr            ~/.claude/skills/pr
ln -s ~/just-got-skills/skills/dev/story         ~/.claude/skills/story
ln -s ~/just-got-skills/skills/dev/tldr          ~/.claude/skills/tldr
ln -s ~/just-got-skills/skills/dev/comments      ~/.claude/skills/comments
ln -s ~/just-got-skills/skills/dev/resolving-conflicts ~/.claude/skills/resolving-conflicts
ln -s ~/just-got-skills/skills/dev/ship          ~/.claude/skills/ship
ln -s ~/just-got-skills/skills/dev/prune         ~/.claude/skills/prune
ln -s ~/just-got-skills/skills/dev/summary       ~/.claude/skills/summary
ln -s ~/just-got-skills/skills/dev/weekly        ~/.claude/skills/weekly
ln -s ~/just-got-skills/skills/dev/unslop        ~/.claude/skills/unslop
ln -s ~/just-got-skills/skills/dev/brain         ~/.claude/skills/brain
```

`git pull` in `~/just-got-skills` then updates every linked skill in place.

> **`copigot` also needs its subagent** — the `skills` CLI installs skills, not agents:
> ```bash
> cp agents/automation-qa-reviewer.md ~/.claude/agents/
> ```
> Without it, `copigot` falls back to running the same checklist inline (the full checklist ships with the skill as `CHECKLIST.md`).
>
> `lean` uses its own reviewer the same way: `cp agents/lean-reviewer.md ~/.claude/agents/`. Without it, `lean` starts any fresh agent with the rules in `REVIEW.md`.

## Reference

### Testing

- **[grooming](./skills/testing/grooming/SKILL.md)** — Briefs you on a task and its design before you review them: the goal and scope, before and after, the main flow, what it touches, design decisions, and where the task and design do not match. Each fact cites its section. Read-only and in chat; it stops for your go-ahead, then hands the unclear spots to `questions`. `/grooming`.
- **[questions](./skills/testing/questions/SKILL.md)** — Review a design, API spec, sequence diagram, or requirements document and return at least two pinpointed questions for its authors. Each question cites the document, section or field, and exact quote, says why it matters for testing, offers answer options, and is ranked Blocking, Important, or Minor. A question the documents already answer is answered with its source, and only the rest go to the author or PO. It needs a `grooming` brief of the same documents first, and runs `grooming` when there is none. On every run it updates local Markdown notes: each quote is highlighted, linked to its question number, and followed by a `> [!question]` callout. No other text changes. `/questions`.
- **[scenario](./skills/testing/scenario/SKILL.md)** — Derive traceable QA scenarios from product designs, API specifications, and sequence diagrams; use independent opinions or debate to examine coverage and ambiguity. Its test-design playbook splits each scenario into test cases (equivalence, boundary, state, decision, role, error) and writes `<feature>-scenarios.json`, which `mindmap` draws for your review before `automate` and `triage` use it.
- **[copigot](./skills/testing/copigot/SKILL.md)** — Severity-tagged QA review of Playwright + TypeScript automation specs (`MUST FIX`/`SHOULD FIX`/`IGNORE`) with `file:line` citations and fix snippets. `/copigot`.
- **[mindmap](./skills/testing/mindmap/SKILL.md)** — QA use-case mind map (`.xmind`) from a feature, user story, or API spec: Validation, Business Scenarios (with security and edge cases at their gates), Open Questions, Coverage Gaps. Saves a Markdown outline to the repo's `docs/testcases/` and renders the `.xmind` next to it; needs Python 3. From a `scenarios.json` file it labels each case with its ID and waits for your approval before `automate`. `/mindmap`.
- **[probe](./skills/testing/probe/SKILL.md)** — Fill `TBD`/`TBC` expected results, such as an error status, code, or message, from the service's source code or a real API call on a test environment. Reads the code path first, runs a control call before any probe, cites `file:line` or the environment, and marks each value `@observed` for the design owner to confirm. Needs Python 3. `/probe`.
- **[defect](./skills/testing/defect/SKILL.md)** — Turn any QA input (screenshot, API response, DevTools output, automation failure) into a developer-ready Jira bug ticket.
- **[impact](./skills/testing/impact/SKILL.md)** — What a change, PR, or diff can break outside its own lines. Names the one fact the change is safe because of and proves it by running real code, rates confirmed risks with `file:line`, lists what was cleared, and turns risks into regression checks. Read-only toward the project. `/impact`.
- **[automate](./skills/testing/automate/SKILL.md)** — Write or fix Playwright + TypeScript tests from a playbook: API, E2E, or a flaky test. Selects the cases to automate with success cases first, merges cases that send the same request, and asserts every expected claim, including the saved data. Copies the steps into the task list, searches before creating a helper or fixture, breaks each new assertion to see it fail, proves stability with `--repeat-each`, and hands the diff to an independent `copigot` review. Never runs git writes. `/automate`.
- **[lean](./skills/testing/lean/SKILL.md)** — Cleans comments out of test code and test cases. A fresh reviewer deletes every comment outside a short keep list (license, external-system limits, ticket links, skip reasons, exported contracts) and flags code that needs a comment as `MUST KILL`; the skill checks the review, fixes accepted flags in scope, offers a test, schema or config check for each claimed constraint, and reports only what a real run proved. Adapted from pstack's `no-comments` and Comment Sicko. `/lean`.
- **[triage](./skills/testing/triage/SKILL.md)** — Sorts a failed Playwright run: classifies each failing or flaky test as a product bug, test defect, flaky test, or environment/data issue, decides against the contract rather than the code, sends low-confidence and money, permission or auth cases to a human, and routes each result to `defect`, `automate`, or the environment owner. Writes `triage.json` and a PR summary. Never edits or re-runs tests, or files tickets. `/triage`.
- **[clinic](./skills/testing/clinic/SKILL.md)** — Where a feature stands in the QA flow. Reads `scenarios.json`, its mind map, `<feature>-coverage.json`, the specs, the Playwright JSON report and `triage.json`; marks each station done, stale, waiting at a gate, or not started; lists open Gate 1 and Gate 2 items with their owners; names the one station or decision to take next. Read-only: runs no station, never commits or opens a PR. `/clinic`.

### Dev

- **[gcm](./skills/dev/gcm/SKILL.md)** — Caveman-style Conventional Commit messages from the working-tree diff; detects mixed concerns and emits a split-commit plan, warns on likely secrets/PII, and lists changed files outside the task's folders, on a watch list (manifests, lockfiles, runner config, env files, snapshots), or crossing 1000 lines (scope check needs Python 3). Copy-paste text only, never runs git. `/gcm`.
- **[pr](./skills/dev/pr/SKILL.md)** — PR title + description from the diff between the current branch and its base branch, using the repo's real test commands. Follows the repo's `.github/PULL_REQUEST_TEMPLATE.md` when present, otherwise Why, What changed, Scope, QA focus, Blast Radius and Verification, plus Links when the branch carries a ticket key or test-case IDs. Says how far the branch is behind its base and tests the merge for conflicts before drafting. Checks the draft against the diff, and says it is not ready to merge when a file outside the scope is not named or new Playwright tests have no run and repeat-each result. Copy-paste text only, never runs git or `gh pr create`. `/pr`.
- **[story](./skills/dev/story/SKILL.md)** — Copy-ready non-defect Jira Stories and Tasks with required requirements fields, testable acceptance criteria, and explicit unresolved questions.
- **[tldr](./skills/dev/tldr/SKILL.md)** — Summarizes a pull request into a Markdown note in the project's Obsidian vault folder (`prs/`): the change by system part, shortened diffs within 20% of the PR's changed lines, tests checked against their assertions, removed tests, open human review threads, and a QA focus list. Read-only toward GitHub and git; needs `gh`, `jq` and Python 3. `/tldr`.
- **[comments](./skills/dev/comments/SKILL.md)** — Pulls every review finding on a PR (inline threads, review bodies including Copilot's overview, conversation comments), gives each a must fix, should fix or ignore verdict against the current code, and fixes only the items the user picks. Read-only on GitHub. `/comments`.
- **[resolving-conflicts](./skills/dev/resolving-conflicts/SKILL.md)** — Resolves a merge or rebase stopped on conflicts: reads why each side changed, resolves every hunk, checks the files that merged cleanly and deletions the later commits still use, runs the project's checks, and prints the `git add` and `--continue` commands for the user. Covers `gh stack` cascades, including the plain-git fallback when a merged base branch was deleted. Never runs git writes. `/resolving-conflicts`.
- **[ship](./skills/dev/ship/SKILL.md)** — Branch name, `gcm` commit plan and, with `pr`, the `pr` details for the current changes in one pass. Prints commands for the user to run. `/ship [pr] [stacked on #N] [jira KEY-123]`.
- **[prune](./skills/dev/prune/SKILL.md)** — Deletes local branches already merged into the default branch with `git branch -d`, and lists squash-merged or unmerged leftovers with their unique commits for the user to decide. `/prune`.
- **[summary](./skills/dev/summary/SKILL.md)** — Turns the current branch into a Slack update for a non-engineer executive: bullets only, under 80 words, plain words, status that says what was not checked. Read-only.
- **[weekly](./skills/dev/weekly/SKILL.md)** — Drafts the weekly team progress note in the vault from merged and open PRs, daily logs and plan status, and leaves the lead's risk and people headings blank. `/weekly [YYYY-MM-DD..YYYY-MM-DD]`.
- **[unslop](./skills/dev/unslop/SKILL.md)** — Removes AI writing patterns from prose and adds a human voice. Vendored from poteto's noodle.
- **[brain](./skills/dev/brain/SKILL.md)** — Claude Code only. Runs a big job with Opus as the planner and the `sonnet-builder`, `opus-builder`, `sonnet-checker`, `haiku-worker` and `automation-qa-reviewer` subagents as the hands. Needs those agents in `~/.claude/agents/`. `/brain`.

## Validate

```bash
python3 scripts/validate_skills.py .
python3 -m unittest discover -s tests -v
```

The first command checks skill packaging, links, references between skills, and the naming rules in `AGENTS.md`. The second protects behavior contracts and the XMind renderer.

## Credits

`impact` is adapted from the `blast-radius` skill in poteto's [pstack](https://github.com/cursor/plugins/tree/main/pstack), Copyright (c) 2026 Lauren Tan, used under the MIT License. The full notice is in [`skills/testing/impact/LICENSE-pstack.txt`](./skills/testing/impact/LICENSE-pstack.txt), which installs with the skill. The skill-writing and behavior rules in `AGENTS.md` draw on its principles, and the `automate` playbook layout (an ownership line, numbered steps copied into the task list, `skip: <reason>`, a Reply line) follows pstack's `playbooks/`.

`resolving-conflicts` started as the `resolving-merge-conflicts` skill from [mattpocock/skills](https://github.com/mattpocock/skills), which removed it in commit `daa01d8`. The text here is rewritten, and the stack rules and checks are local additions.

`unslop` is copied verbatim from poteto's [noodle](https://github.com/poteto/noodle) at commit `82d2921`, Copyright (c) 2026 Lauren Tan, used under the MIT License. The full notice is in [`skills/dev/unslop/LICENSE-noodle.txt`](./skills/dev/unslop/LICENSE-noodle.txt).
