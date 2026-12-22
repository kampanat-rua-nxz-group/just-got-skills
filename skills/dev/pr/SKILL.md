---
name: "pr"
description: Use when the user asks to draft, write, or improve a pull request title or description from a branch diff, including the /pr trigger.
model: sonnet
---

# pr — pull request title & description generator

Create a Conventional-Commit-style pull request title and description from a branch diff. **Read-only — never run `git commit`, `git add`, `git push`, or `gh pr create`.**

## Workflow

Start with one command from the repo root: `python3 <skill-dir>/scripts/gather.py`, where `<skill-dir>` is the folder of this file. Add `--base <ref>` when the user named a parent. It prints `Head:`, `Base:` with the reason, the `Behind base:` line, `Template:` and the test commands from `package.json` and CI. That settles steps 1, 3 and 4; step 5 still checks the README. Run those steps by hand only when the script exits non-zero or Python 3 is missing; the commands below are what it runs.

1. **Detect the base branch.** Complete this step when a base is identified; ask the user only if none of these yields one:
   - **Named parent.** If the user names a parent PR or branch ("stacked on #15", "based on X"), use it: `gh pr view <n> --json headRefName,baseRefName`, `git fetch origin <headRefName>`, base = `<headRefName>`, compare against `origin/<headRefName>`.
   - **Stacked-parent probe.** Otherwise, before falling back to `main`, check whether HEAD sits on another open PR: `gh pr list --state open --json number,headRefName,headRefOid`; keep each PR whose `headRefOid` is an ancestor of HEAD (`git merge-base --is-ancestor <oid> HEAD`) and is not HEAD itself, and pick the one with the fewest commits in `git rev-list --count <oid>..HEAD`. Say which PR you stacked on.
   - **Parent without a PR.** If the PR probe finds no parent, check remote branches before falling back, because a pushed parent may have no PR yet: `git for-each-ref refs/remotes/origin --format='%(refname:short) %(objectname) %(symref)'`. Skip lines with a symref (`origin/HEAD`, which some git versions list as plain `origin`), main, master and HEAD's own upstream (`git rev-parse --abbrev-ref @{upstream}`). Keep each tip that is an ancestor of HEAD (`git merge-base --is-ancestor <oid> HEAD`), is not HEAD itself, and is not already in main (`git merge-base --is-ancestor <oid> origin/main` fails), so merged branches drop out. Pick the one with the fewest commits in `git rev-list --count <oid>..HEAD`. Use that ref (already `origin/<name>`) as the base, say it has no PR, and write `Stacked on #<parent PR number>` as a placeholder in step 7. Tell the user to open the parent PR first.
   - **Default.** Try `main`, then `master` — `git show-ref --verify --quiet refs/heads/main || git show-ref --verify --quiet refs/heads/master` — or check the remote default with `git remote show origin`.
2. **Gather branch intent** (read-only):
   - `git log <base>..HEAD --oneline` — commit history for this branch
   - `git diff <base>...HEAD --stat` — files touched, at a glance
   - For files that materially shape intent (new services, migrations, config, non-trivial logic), read their full diffs; don't dump an entire large diff blindly.
   Complete this step when the branch's primary change and any secondary concerns are clear.
3. **Check the branch against its base.** Fetch the base (`git fetch origin <base>`), then count `git rev-list --left-right --count origin/<base>...HEAD`: the first number is commits behind, the second commits ahead. When behind is above 0:
   - Test the merge with `git merge-tree --write-tree origin/<base> HEAD`. Exit 1 lists conflicted files. On git older than 2.38, which lacks `--write-tree`, say the conflict check did not run.
   - List the files both sides changed: `git diff --name-only HEAD...origin/<base>` against `git diff --name-only origin/<base>...HEAD`.
   - With conflicts or shared files, tell the user before drafting. Give the rebase as its own block that ends at the rebase (`git fetch origin && git rebase origin/<base>`), and leave a `## Verification` item unticked until the changed tests run on the rebased branch. The push goes in a later block.
   Complete this step with the `Behind base:` line for the output: `0`, or `<n> commits, conflicts: none | <files>, shared files: none | <files>`.
4. **Choose the body template.** Read `.github/PULL_REQUEST_TEMPLATE.md` from the branch being drafted: `git show <branch>:.github/PULL_REQUEST_TEMPLATE.md`. Complete this step when one template is chosen:
   - File exists → **repo template**.
   - File absent → **skill template** (step 7).
5. **Discover repository verification.** Check `package.json` scripts, README "Commands"/"Usage" sections, or CI config (`.github/workflows/*.yml`) for the actual test, typecheck, and migration commands. Complete this step with repository-derived commands only; never invent generic commands.
6. **Draft the title.** Use Conventional Commit format (`type(scope): subject`), imperative mood, and no more than 70 characters. Complete this step when the title represents the dominant branch concern; if concerns are mixed, reserve the secondary ones for the summary.
7. **Draft the description** from the template chosen in step 4. For a stacked PR (step 1 picked a parent PR), open the body with `Stacked on #<n>. Retarget to <parent's base> after #<n> merges.`
   - **Repo template:** keep its headings, order, and checklists. Replace each HTML-comment prompt and placeholder with branch content; tick a checkbox only when the diff or a step-5 command proves it. Put summary-style content (what changed **and why**) and step-5 verification in the sections closest to them. Write `N/A` in a section the branch does not touch. Complete this step when every template section is filled or marked `N/A`.
   - **Skill template:** 40 lines or fewer, with these sections in order. Complete this step when each holds branch content:
     - `## Why` — the ticket key and the one-line goal, or the problem the branch solves.
     - `## What changed` — bullets; each states a behavior that changed **and why**, inferred from commit messages and code intent, not a restatement of the diff stat.
     - `## Scope` — the folders the branch covers, what it leaves alone, and each changed file outside those folders with its reason, or `none`.
     - `## QA focus` — what a reviewer checks first, with `file:line`.
     - `## Blast Radius` — shared code the branch touches and what imports it, or `none` when the branch only adds files.
     - `## Verification` — checklist (`- [ ]`) of the repo's real commands from step 5, each with its result once step 8 runs it. When the branch adds Playwright tests, include the run with its summary and the `--repeat-each=5 --retries=0` run with its summary.
     - Add `## Links` only when the branch name, the commits or the user give a ticket key or test-case IDs; list each.

8. **Verify the checklists.** Before showing the draft, check every checklist item in the body: the `## Verification` items and any checklist from the repo template. Run each item that a local, read-only command can check, from the repo root. Tick `- [x]` only when the command ran in this session and its output shows a pass. Read the output, not only the exit code: a secret scan that hits only docs quoting the scan command exits as a failure and reads as a pass, so word that ticked item to say what the pass means. Leave `- [ ]` on every item you did not run: ones that need an app or a deployed environment, and commands that write files or change git state. A failed check stays `- [ ]` and goes to the user with its output. A reason for leaving an item unticked is a claim and needs evidence: it is either one of the rules above (writes files, needs an app or a deployed environment) or a fact checked in this session, such as `ls e2e/configs` before saying env files are missing. A local suite that writes only report output such as `test-results/` is runnable, so run it. When a suite fails, read its first error and any web server log, and check the repo's AGENTS.md for known rerun quirks, before reporting it. Never show the draft before this step ends. Complete this step when every checklist item is either ticked with run evidence or unticked with a stated reason.

   **Then check the body against the diff.** Save the draft to a temporary file outside the repo and run `python3 <skill-dir>/scripts/check_body.py --base <base> --allow <folder> <body file>`, with one `--allow` per folder under `In:` in `## Scope`. Fix the body and run it again until only missing run evidence is left:
      - `not named in ## Scope: <file>` → name the file with its reason. Never widen `--allow` to hide it.
      - `Run result: missing` or `Repeat-each: missing` → copy the command and its summary line from a run in this session or one the user pasted. With no such run, write `not run` and the reason in the body. Never write a count you did not see.
      - `Repeat-each: not clean` → keep the real counts in the body and report the failing test.
      Complete this step when the script prints `Ready: yes`, or when each line still open goes into the output as `Not ready to merge:`.

## Output format

Output the PR details, not a `gh pr create` command. The user pastes each field into the PR form by hand. Show the draft only after step 8 is done. Use this layout, in this order:

1. A details list, one line each: `Base: <detected base>`, `Head: <branch>`, `Draft: yes` (only when the user asked for a draft), `Assignee: me` (omit only if the user said not to), `Reviewers: <logins the user named, or none>`, `Behind base: <step 3 result>`. For a stacked PR, add `Stacked on: #<n>`.
2. The title, alone in a fenced block with no language tag. Name the field on the line above the block ("Title").
3. The body, alone in a fenced block with no language tag, after a line naming the field ("Description"). Make the fence longer than any backtick run inside the body (use four backticks when the body holds a code fence). The body follows the template chosen in step 4. Checklist items carry the state step 8 left them in.
4. A verification note after the blocks: one line per unticked checklist item, starting `Not verified:` and naming the reason, and one line per failed check with its output. When the body check ended with `Ready: no`, put one line per open item first, starting `Not ready to merge:`, with the command that closes it, such as the `--repeat-each=5 --retries=0` run. Write `All checklist items verified` when none apply. Nothing else.

Skill-template example:

````
Base: main
Head: feature/my-branch
Assignee: me
Reviewers: login1, login2
Behind base: 0

Title
```
type(scope): subject
```

Description
```
## Why
QA-123: <one-line goal>

## What changed
- <behavior and why>

## Scope
In: <folders>. Out: <what the branch leaves alone>.
Files outside scope: none

## QA focus
- <what to check first> at <file:line>

## Blast Radius
<shared code touched and its importers, or none>

## Verification
- [x] `<repo command>` -> <N passed> (ran in this session)
- [ ] <item not run> (needs a deployed environment)

## Links
- Jira: QA-123
```

Not verified: <item not run>, needs a deployed environment.
````

When drafting for multiple branches in one request, emit one such set per branch, in the order the branches were given, each headed by its branch name.

## Failure handling

- If a base cannot be detected, ask the user which branch to compare before drafting.
- If no test/build command is discoverable in `package.json`, README, or CI, say so explicitly and mark fallback verification steps as unverified.
