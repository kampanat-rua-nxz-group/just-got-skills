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

1. Start clean. `git status --short` is empty, or name the changes already there.
2. Learn the repo. Read `package.json`, the Playwright config and the repo's `AGENTS.md` or `CLAUDE.md`. Note the spec, support and schema folders and the test command. The playbooks write `npx playwright test`; use the repo's own command with the same flags when it has one.
3. Create the branch `<type>/<JIRA-KEY>-<slug>` from the up-to-date base: `test` for new tests, `fix` for a flaky fix. When another agent works in this repo, use a separate worktree.
4. Record the base: the commit, or a tree snapshot when the work stays uncommitted.

## Finish (every playbook)

1. Scope check. Run `git status --short` and `git diff --stat`. Name each changed file outside the spec, support and schema folders, then revert it or give the reason the task needs it.
2. Record the head the same way as the base. Hand the base-to-head range to a reviewer that did not write the code: invoke `copigot` in a fresh agent, or ask the user for a reviewer. When no fresh agent can be started, return the range and ask the caller to run `copigot`, and keep the step in the task list as `skip: no fresh agent, range <base>..<head> handed to the caller`. Fix accepted findings as a new unit, starting from the playbook's run step.
3. Draft the commit message: invoke `gcm`. The human runs every `git add`, `git commit` and `git push`.

## Rules for every run

- A pass claim carries the command and its summary line from this session. A run that executed 0 tests is a failure.
- Each expected value comes from the requirement, the API contract or a TestRail case. A value read from code or a live call is `@observed`: invoke `probe` to find it, and it stays `@observed` until its owner confirms it.
