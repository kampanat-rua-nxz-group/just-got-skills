---
name: "ship"
description: Branch name, commit split and PR command for the current changes, in one pass. Prints commands for the user to run.
disable-model-invocation: true
argument-hint: "[pr] [stacked on #N] [jira KEY-123]"
model: sonnet
---

# ship

One pass from a dirty working tree to commands the user pastes. The user signs and authors every commit, so this skill prints `git` and `gh` commands and runs only read-only ones.

## Steps

1. **Read the tree.** `git status --short`, `git branch --show-current`, `git log -5 --oneline`. Done when you know the current branch, whether it is the default branch, and which files changed.
2. **Branch.** On the default branch, or when the arguments ask for a new branch: derive a name from the change, in the pattern of the ten most recent remote branches (`git branch -r --sort=-committerdate`). Include the Jira key when the arguments give one. Done when one `git switch -c <name>` line is ready. Already on a feature branch: skip this step.
3. **Commits.** Follow the `gcm` skill in full for the commit plan. Done when every changed file sits in exactly one commit of the plan.
4. **PR, when the arguments include `pr`.** Follow the `pr` skill in full, passing on "stacked on #N" and the Jira key. Its checklist verification still applies. Done when the PR details (details list, title, description) are ready with every checklist item ticked or marked not verified.

## Output

One fenced `bash` block in run order: the branch line, the commit plan, then `git push -u origin <branch>` when a PR was asked for. Under the block, one line: `Run tests/typecheck before committing`. When a PR was asked for, follow with the PR details in the `pr` output layout (details list, Title block, Description block, verification note). Do not emit a `gh pr create` command.
