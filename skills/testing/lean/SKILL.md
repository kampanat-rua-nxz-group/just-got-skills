---
name: "lean"
description: Use after writing or editing a test scenario, test case, UI/E2E test, or API, integration or contract test, when cleaning comments or lint suppressions in test files, or when the user invokes /lean. A fresh reviewer deletes every comment outside a short keep list and flags code that needs a comment to make sense; this skill fixes the accepted flags, offers checks for claimed constraints, and reports only what a real run proved.
argument-hint: "[files or diff; default: diff against main]"
---

# lean — tests without comment slop

Hand the scope to a fresh reviewer, act on the findings you accept, and prove each fix with a real run. The reviewer's rules live in [REVIEW.md](REVIEW.md). Do not restate them.

## Scope

The caller's files or diff. Otherwise the current diff against the base branch, default `main`, including uncommitted changes.

## Steps

1. **Review.** Give the scope and the absolute path of `REVIEW.md` to a fresh agent that did not write the code, using this prompt:

   ```
   Apply <absolute path>/REVIEW.md to this scope: <files or diff range>.
   Edit comment and suppression lines only. Return the report format in REVIEW.md.
   ```

   When no fresh agent can be started, apply `REVIEW.md` yourself as a separate pass before any fix, and report `skip: no fresh agent`.

2. **Check the review.** Read the report and its diff. Reject:
   - Edits to test logic, assertions, or application code.
   - Edits outside the scope.
   - Deletions of a comment that meets a keep clause. Restore only with the exact clause and proof inside the scope.
   - `MUST KILL` flags with a wrong reason, or flags on code that is correct as written.
   - A comment block left as a fragment. Read the comment lines next to each deletion in the review diff (`git diff -U2`).
   - A deleted comment about our own surprising code with no `MUST KILL` and no reason it is not surprising.

   Keep `MUST KILL` flags on our own surprising code, and do not restore those comments. Check that every lint and TypeScript suppression in scope was judged. Before you accept a thin `IMPORTANT` or `do not remove` call, trace its symbol yourself. If a deletion is still ambiguous, leave it deleted. If a kept comment is refuted or still ambiguous, delete it.

   When you reject a report, revert its diff and rerun the review once with the failure named. If the second report is also rejected, report it open and stop.

3. **Fix accepted flags.** Fix a trivial flag directly: rename, delete a dead path, drop a parameter, or use the real API. When a fix needs a new shape, write the sketch in the report first, then make the smallest root-cause fix in scope. Remove each named workaround. Do not add a guard that hides the symptom. When the root cause is outside the scope, fix the in-scope part and report the rest open.

   While fixing:
   - Name the test by its behavior: `rejects transfer when balance is below amount`, not `transfer 2`.
   - Reuse an existing helper, fixture, or page object. Add a helper only when the same steps repeat in 3 tests. Remove a helper that wraps one call.
   - Mock only what we do not own: third-party APIs, time, randomness. Never mock the system under test.
   - Take expected values from the current requirement, acceptance criteria, or API spec, not from the code or an old spec. Mark a value you cannot source `TBD`.

4. **Offer checks for constraints.** For each item under Constraints in the report, offer the cheapest check in scope that fails when the constraint breaks:

   | Comment claimed | Offer |
   |---|---|
   | `do not change: response must have these fields` | A schema assertion (Zod, JSON Schema) in the contract test |
   | `keep timeout at 30s` | A named value in config |
   | `do not edit this test data` | A fixture or factory, plus an assertion on the fields the test depends on |
   | `must run after the create test` | A test that creates its own data |

   Wait for the user's approval. In an unattended run, encode only what the caller approved in advance. If approved, add the check, then delete the comment. Otherwise delete the comment and report the constraint open.

5. **Prove it.** Run every test in scope with the repo's test command. For each new check, break the value it guards, see it fail, and revert. For UI tests, run `--repeat-each=5` or the repo's equivalent. Do not edit an assertion to make a failing test pass: report the failure.

6. **Report.**
   - Deletion count, restored comments with their keep clause, and reruns.
   - The sketch, if one was needed, and each fix with `file:line`.
   - Constraint checks offered, added, and left open.
   - The run command, pass and fail counts, and an output excerpt. Anything not run is labeled `not run` with the reason.
   - Other open work.

## Conditional setup: Claude Code

The dedicated reviewer can be installed by copying `agents/lean-reviewer.md` from this repo into `~/.claude/agents/` (global) or `<project>/.claude/agents/`. If installed, invoke the `Agent` tool with `subagent_type: "lean-reviewer"` and the Step 1 prompt. Without it, start any fresh general agent with the same prompt.
