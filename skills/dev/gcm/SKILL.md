---
name: gcm
description: Use when the user asks for Conventional Commit wording, wants to commit current changes, needs a commit split, or invokes gcm.
model: haiku
---

# gcm — git commit message generator

Generates Conventional Commit messages from the diff. **Emits copy-paste text only — never runs `git add`/`commit`/`push`.**

Out of scope: amend, rebase, hook fixes. Wording and staging plans only.

## Workflow

1. **Read the diff** (read-only): `git status --short`, `git diff --staged`, `git diff`. Note which files are already staged — respect existing staging, don't silently override it.
2. **Scope check**: when Python 3 is available, run `python3 <skill-dir>/scripts/scope_check.py --allow <path>`, one `--allow` per folder the task covers. Without `--allow` it checks only the watch list (manifests, lockfiles, runner config, env files, snapshots); add `--base <ref>` to check a whole branch. Each `watch list:`, `outside scope:` or `crossed 1000 lines:` line needs a reason from the task, or the file leaves the commit plan. List these lines above the commands. Exit 2 means git could not read the base; say so.
3. **Single concern or many?** Group changed files by meaning. Type must be one of the commitlint `config-conventional` set: `build` `chore` `ci` `docs` `feat` `fix` `perf` `refactor` `revert` `style` `test`. One concern → one commit; multiple → split plan.
4. **Mixed-hunk files**: one file mixing concerns can't be split with `git add <file>` and requires `git add -p`. Interactive commands cannot be pasted into a batch and must never be run by this skill. When any file contains mixed concerns, read [REFERENCE.md](REFERENCE.md#interactive-staging) before producing output; it defines the required hunk-by-hunk walkthrough and accounting rule.
5. **Secret/PII check (heuristic)**: scan for long digit runs (card/national IDs) and `key=`/`token`/`secret`/`password` patterns. On a hit, warn `Diff may contain a secret/PII — review before committing` and never echo the literal value.
6. **Commitlint validate**: before presenting a message, pipe the drafted header (and body, via `--edit`) through the repo's commitlint config, e.g. `echo "<header>" | npx commitlint`. If it fails, fix the wording and re-check — don't hand the user a message that would fail the commit hook. If no commitlint config exists in the repo, skip this step silently.

## Output format

English, Conventional Commits (commitlint `config-conventional`), in caveman style: short,
plain, direct phrases. Use a concrete verb and object; drop filler words and articles when
meaning stays clear. Keep exact code identifiers when needed. Body bullets use the same style.
Add body bullets when the change spans multiple files. Enforce:

- **Every line ≤ 100 chars** — the whole message: the `type(scope): subject` header and each body/footer line. Tighten wording, push detail to bullets, or wrap long bullets across lines; never exceed.
- **Subject** lowercase start (no sentence/start/pascal/upper case), **no trailing period**.
- **Type** lowercase, from the set above.
- **Blank line** before body and before footer; **subject and type never empty**.

Full rule table (levels, breaking-change syntax) in [`REFERENCE.md`](REFERENCE.md).

Emit runnable lines only — the `git commit -m` args *are* the message, so don't also print a separate message block. Each `-m` = one paragraph/bullet; use full `git commit -m`, not an alias.

```
git add path/to/file.ts
git commit -m "fix: stop auth crash on missing card ID" -m "- guard missing debCardId" -m "- handle missing CON_CODE"
```

### Split plan (multiple concerns)

Numbered, **sequential** — run in order. Emit as a plain code block so it copy-pastes cleanly (no blockquote):

```
# 1.
git add auth/*.ts
git commit -m "feat(auth): ..." -m "..."

# 2.
git add tests/*.spec.ts
git commit -m "test: ..." -m "..."
```

If a file is already staged that doesn't belong to step 1, say so — the user resets it first.

## Always end with

`Run tests/typecheck before committing` (no commits with failing tests or type errors).
