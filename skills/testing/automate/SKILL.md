---
name: "automate"
description: Use when writing or fixing Playwright and TypeScript automation tests, such as an API, integration or contract test, a UI or end-to-end journey, or a flaky test, or when the user invokes /automate.
argument-hint: "[api | e2e | flaky] [Jira key, case IDs or spec path]"
---

# automate — Playwright tests that prove behavior

Pick one playbook, copy its steps into the task list, and work them in order. Each test you write fails when the behavior is wrong and passes when only the internals change.

## Pick the playbook

| Task | Playbook |
|---|---|
| API, integration or contract test | [api.md](api.md) |
| UI or end-to-end journey | [e2e.md](e2e.md) |
| A test that passes and fails on the same code | [flaky.md](flaky.md) |

Ask the user when the task fits none of them.

## Copy the steps before you work

Copy every step of the playbook into the session's task list before you start step 1, in the playbook's order and words. A step you skip stays in the list as `skip: <reason>`, and the reply reports it.

## Start (every playbook)

`<skill-dir>` is the folder of this file.

1. Start clean. Run `python3 <skill-dir>/scripts/workspace.py start`. It prints the branch, the working-tree state, the Playwright config with its `testDir`, the test scripts in `package.json`, and `Base: <tree>`. The tree must show clean, or name the changes already there.
2. Learn the repo. Read the repo's `AGENTS.md` or `CLAUDE.md`, and the config or `package.json` only where the start output leaves a question. Note the spec, support and schema folders and the test command. The playbooks write `npx playwright test`; use the repo's own command with the same flags when it has one.
3. Create the branch `<type>/<JIRA-KEY>-<slug>` from the up-to-date base: `test` for new tests, `fix` for a flaky fix. When another agent works in this repo, use a separate worktree.
4. Record the base: the `Base:` tree from step 1, or the commit when you commit as you go.

## Finish (every playbook)

1. Scope check. Run `python3 <skill-dir>/scripts/workspace.py finish --base <tree> --allow <specs> --allow <support> --allow <schemas>`, plus `--allow` for the coverage file and the env defaults file when you changed them. It prints `Head: <tree>`, the diff stat and one `outside scope:` line per file outside those folders. Revert each such file or give the reason the task needs it.
2. Hand the base-to-head range to a reviewer that did not write the code: invoke `copigot` in a fresh agent, or ask the user for a reviewer. When no fresh agent can be started, return the range and ask the caller to run `copigot`, and keep the step in the task list as `skip: no fresh agent, range <base>..<head> handed to the caller`. Fix accepted findings as a new unit, starting from the playbook's run step.
3. Draft the commit message: invoke `gcm`. The human runs every `git add`, `git commit` and `git push`.

## Rules for every run

- Run every Playwright command in the playbooks through `python3 <skill-dir>/scripts/run.py [--cmd "<repo command>"] -- <args>`. It adds the JSON reporter and prints the command, `ran N: passed P, failed F, flaky K, skipped S`, the failure count, and the first error with its trace path. Its exit code is the verdict. With Python 3 missing, run the command directly and read the summary yourself.
- A file path narrows the target project only. Its `dependencies` in the Playwright config still run in full. Before running a few specs, read the config; when the project has dependencies and their auth state is already stored, pass `--project=<name> --no-deps`.
- The env defaults file, such as `configs/.env.defaults` or `.env.default` (either spelling, `.env.defaults` below), holds settings every environment shares. Add a missing endpoint path to it as `<NAME>_PATH=/v1/...`, in the file's own order and naming, without asking. Look up the key by name, such as `grep -n '^<NAME>_PATH=' <file>`, and do not print the whole file. Never add a secret, a host or a value that differs per environment. Read the path only from that key, with no hardcoded fallback in the code. When the runtime refuses to read or edit the file, give the user the exact line and say the tests need it.
- Run linters and formatters on the source folders you changed, never on `.`: a repo-wide run can print session tokens from gitignored auth files.
- A pass claim carries the command and its summary line from this session. A run that executed 0 tests is a failure.
- Each expected value comes from the requirement, the API contract or a TestRail case. A value read from code or a live call is `@observed`: invoke `probe` to find it, and it stays `@observed` until its owner confirms it. A ready case in `scenarios.json` already has its source, including current behavior for `work: behavior-preserving`.
