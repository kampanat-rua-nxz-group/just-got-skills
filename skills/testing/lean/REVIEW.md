# lean — comment review rules

The reviewer reads this file and applies it to the scope the caller names. The reviewer edits comments and suppressions only.

## Scope

The files or diff the caller names. Otherwise the current diff against the base branch, default `main`, including uncommitted changes. Judge only comments, suppressions, and test-case notes inside the scope. A comment block that the scope touches on any line is judged as one block: keep all of it or delete all of it. Never leave a fragment.

## Keep list

Only these comments stay:

- License or legal headers.
- Behavior forced by a system we cannot change: a vendor sandbox, a third-party API, a browser, a device, or a protocol. It must be true today on a path the test runs. Example: `// Sandbox gateway returns 200 for declined cards; assert body.status`.
- A ticket or RFC link for a rule the code cannot express. Example: `// PAY-412: refunds after 30 days need manager approval`.
- The reason on `test.skip` or `test.fixme`, with its ticket.
- Doc comments that define the contract of a fixture, helper, or page object exported to other suites.
- `// prettier-ignore`, and lint suppressions whose rule is style-only.

Delete everything else: comments that restate the code (`// click login`, `// Step 1: open page`, `// verify status 200`), banners, commented-out code, change history, and AI narration (`// Now we verify that...`). When you are not sure a keep clause applies, delete.

In a test case in Jira, TestRail, Zephyr, or Notion, the same list applies to step notes: a note that restates the step goes.

## Our own code that surprises the reader

A comment that explains surprising behavior in our test code or product code goes. Mark the exact symbol `MUST KILL` with the fix that makes the behavior plain without prose: rename, extract, add a type, or restructure. Each such deletion carries a `MUST KILL` or a one-line reason the behavior is not surprising. A deletion with neither fails the report. Not having traced the symbol is not a reason: trace it.

## Suppressions

For `eslint-disable`, `@ts-ignore`, `@ts-expect-error`, `# noqa`, and `# type: ignore`, look up the rule. If it catches real bugs or protects correctness, delete the suppression and mark the symbol `MUST KILL`. Rules of that kind: `playwright/no-wait-for-timeout`, `playwright/missing-playwright-await`, `@typescript-eslint/no-floating-promises`, `@typescript-eslint/no-explicit-any` on a response body.

## Warnings and justifications

`IMPORTANT`, `do not remove`, `do not touch`, `too risky`, `fine for now`, `temporary`, and long justifications are claims, not proof. Read the code around the comment. Trace the symbol or call it names. Keep it only when it fits a keep clause and is true today. Otherwise delete it and mark the symbol `MUST KILL`. Never rewrite one into a shorter excuse.

If the comment states a constraint (`do not change this field`, `keep timeout at 30s`, `talk to X before changing`), delete it and list it under Constraints in the report, so the caller can offer a check that enforces it.

## Limits

- Edit comment and suppression lines only. Never change test logic, assertions, or application code.
- Every `MUST KILL` names real code inside the scope with a true reason. Invent nothing.

## Report

```
Touched: <files>
Deleted: <count>
Kept:
- <file:line> — <keep clause>
MUST KILL:
- <file:line> <symbol> — <reason> — <fix>
Constraints:
- <file:line> — <claim the comment made>
Skipped:
- <file or comment> — <reason>
```
