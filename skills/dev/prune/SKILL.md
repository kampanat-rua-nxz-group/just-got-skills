---
name: prune
description: Use when the user asks to prune, clean up, or delete stale local git branches, including branches whose remote is gone.
disable-model-invocation: true
---

# Prune local branches

Deletes local branches already merged into the default branch, and reports the rest for the user to decide. Run every command from the repo root. Deletion uses `git branch -d`, which refuses any branch with commits missing from the base, so the automatic step can never lose work.

## Steps

1. Refresh remote state and find the base branch.

   ```bash
   git fetch --prune
   base=$(git symbolic-ref --short refs/remotes/origin/HEAD | sed 's|^origin/||'); echo "$base"
   ```

   If `symbolic-ref` fails, run `git remote set-head origin --auto` once and retry. Done when `$base` prints a branch name.

2. List the deletable set. These are branches merged into `$base`, minus the base itself and any branch checked out in a worktree (current checkout included).

   ```bash
   git branch --merged "$base" --format='%(if)%(worktreepath)%(then)%(else)%(refname:short)%(end)' | grep -vxF -e "$base" -e ''
   ```

3. Delete that set with `-d`. The user's request to prune covers this step, because every branch in it is fully merged.

   ```bash
   git branch --merged "$base" --format='%(if)%(worktreepath)%(then)%(else)%(refname:short)%(end)' | grep -vxF -e "$base" -e '' | xargs -r git branch -d
   ```

4. Find leftovers whose remote branch is gone but which are not merged. These were often squash-merged, so their commits have new hashes on `$base`.

   ```bash
   git for-each-ref refs/heads --format='%(refname:short) %(upstream:track)' | awk '$ 2=="[gone]"{print $ 1}' | while read -r b; do git merge-base --is-ancestor "$b" "$base" || echo "$b"; done
   ```

   For each hit, show `git log --oneline "$base..<branch>"` so the user sees what is unique to it.

5. Report, then stop. Done when every local branch other than `$base` is accounted for in one of these groups:
   - deleted (list them);
   - kept because a worktree has it checked out (name the worktree path from `git worktree list`);
   - kept because it still exists on the remote and is unmerged;
   - kept because its remote is gone but it is unmerged. Give the `git branch -D <branch>` command for the user to run, or run it only after they confirm that branch by name.

## Guardrails

- Force-delete (`-D`) only a branch the user named after seeing its unique commits.
- Leave worktrees in place. Removing one is the user's call; offer the `git worktree remove` command instead.
- A deleted branch's commit stays recoverable while git keeps the object: `git branch <name> <sha>`, with the sha from the `Deleted branch ... (was <sha>)` line. Include those lines in the report.
