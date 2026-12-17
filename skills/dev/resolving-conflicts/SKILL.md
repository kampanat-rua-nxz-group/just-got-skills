---
name: "resolving-conflicts"
description: "Use when a git merge or rebase stopped on conflicts, when the user asks to resolve conflicts or dry-run a merge, or when a gh stack cascading rebase across stacked PRs needs fixing."
---

# resolving-conflicts

Resolve the conflicts of a merge or rebase in progress, prove the result with the project's checks, and hand every git write to the user.

## Steps

1. **Read the state.** Run `git status`, read the conflicting files and the recent history of both sides. Then check for a stack with `gh stack view --json`. When it lists the branch being rebased (`git status` names it during a rebase), the Stack rules below apply for the rest of the run.
   - **Detached HEAD:** during a rebase `gh stack view --json` fails with `failed to get current branch: git: not on any branch`. That means unknown, not "no stack". Read the branch from `cat "$(git rev-parse --git-path rebase-merge/head-name)"`, look for gh stack's banner in the output the user pasted, or ask whether `gh stack rebase` started the rebase. Until that is settled, give both handoffs in step 5.
   - **Nothing in progress** (no `MERGE_HEAD`, no rebase directory): dry-run with `git merge-tree --write-tree --name-only HEAD <target>`, report the conflicting files, and ask before starting `git merge --no-commit --no-ff <target>`. When the user has no preference, propose a merge: a rebase stops once per replayed commit, and each stop needs a `git add` and a `--continue` from the user.
   - **Rebase stop:** check whether the stopped commit is already upstream: `git merge-base --is-ancestor "$(git rev-parse REBASE_HEAD)" "$(cat "$(git rev-parse --git-path rebase-merge/onto)")"`. Exit 0 means upstream holds it, often in a later form. Resolve to the upstream side and hand off `git rebase --skip`, because `--continue` fails on an empty result. Read `git-rebase-todo` in the same folder and name any other commit there that is already upstream.
   - **Directory renames:** a file the other side added in a folder this side renamed shows as `AU` at the new path with the other side's content. Rename detection already placed it, so it only needs staging.
   - **Outside the hunks:** list the files both sides changed that merged without a conflict, and the files the incoming side newly tracks (config, env defaults, fixtures). Two additions at the same spot merge cleanly into duplicate keys, and a newly tracked config file drops settings the other side only had locally.
   - **Deleted on one side:** when one side deletes a symbol or a data key, grep the commits still to replay for its users: `git grep -n <symbol> <sha>` for each pick in `git-rebase-todo`. A caller that merged cleanly fails at compile time, not as a conflict, so run typecheck at every stop, not only at the end.

2. **Find why each side changed.** For each conflict, read the commit messages, the PRs and the tickets behind both sides. A resolution needs both intents, not only both texts.

3. **Resolve every hunk.** Keep both intents where they fit together. Where they cannot, keep the one that matches the merge's goal and note the trade-off. Add no new behavior. When one file holds nested marker sets, rebuild the whole block from the two sides (`git show :2:<file>` and `git show :3:<file>`) instead of fixing marker by marker. Read the cleanly merged files from step 1 for duplicate keys in object literals, interfaces and JSON fixtures. Ask before any `--abort`.

4. **Run the project's checks.** Find them in the repo (typecheck, then tests, then format) and fix what the merge broke. At a rebase stop, first check whether a later commit already fixes the break: `git grep -n <broken symbol> "$(cat "$(git rev-parse --git-path rebase-merge/orig-head)")"`. When the original tip already uses the new name, leave the break, say so in the handoff, and run the full checks after the last pick; fixing it now makes a new conflict at that later commit. If the merge changed the lockfile, reinstall from it before trusting a test failure. Run the integration or e2e suite too. When a rebase replaces an earlier merge onto the same base, compare the tree with the old merge commit (`git diff --stat <old-merge> -- .`); lines only that merge added are lost without a conflict.

5. **Hand off the finish.** Stop before staging. Print the `git add` and `git commit` commands, or `git rebase --continue`, or the `git rebase --skip` from step 1, for the user to run. A `--continue` in a multi-commit rebase can stop again: treat each new stop as a new conflict and start again at step 1.

## Stack rules (gh stack)

These apply when step 1 found a stack. `[verified]` means seen in the `gh stack` v0.3.0 help text or in a real run. `[unverified]` means not yet tried in a real conflict.

- The conflict sits on one layer of the stack, and every branch above is rebased onto the result, so a wrong resolution spreads upward. In step 2, also read the PR of the layer below, listed in `gh stack view --json`. [verified]
- Abort with `gh stack rebase --abort`, not `git rebase --abort`. It restores every stack branch. The step 3 rule to ask first still applies. [verified]
- The step 5 handoff for a stack is `git add <files>`, then `gh stack rebase --continue`. Whether `--continue` needs the files staged first is [unverified].
- The cascade can stop again on a higher branch. Treat each stop as a new conflict and start again at step 1 for that branch. [unverified]
- After the cascade finishes, print `gh stack push` for the user. Never run `gh stack push`, `sync`, `submit` or `merge` yourself: each one pushes to the remote or changes PRs. [verified]
- To start a stack update, suggest `gh stack rebase` (a local cascade). `gh stack sync` also pushes, and on a conflict it restores every branch and says to run `gh stack rebase` anyway. [verified]
- `gh stack rebase` stops with `fatal: ambiguous argument '<branch>'` when a branch in the stack's metadata was merged and deleted. Fall back to plain git from the top branch: `git rebase --update-refs --onto <new parent> <old base commit>`. It moves every branch in between. [verified]
- Before that one command, run `git merge-base --is-ancestor <branch> <top>` for each stack branch. A branch that is not an ancestor of the top has commits the top lacks, and one `--update-refs` from the top drops them from every branch above. Rebase that branch onto its parent first, then run `--update-refs --onto <it> <its old tip>` from the top. [verified]
- `gh stack modify` needs a real terminal tab. A `!` prefix or any shell without a TTY fails with `modify requires an interactive terminal`, so hand it to the user for their own terminal. Use it to drop a stale merged branch, never `unstack`. [verified] Editing `.git/gh-stack` by hand after a backup is the route without a terminal. [unverified]

When you use an `[unverified]` item, report what it did so the marker can be updated.
