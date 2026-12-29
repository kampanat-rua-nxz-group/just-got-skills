# E2E test playbook

**You own the user's journey. The test reads like the behavior it checks.**

1. Run Start from [SKILL.md](SKILL.md).
2. Sort the journey cases with [cases.md](cases.md): select, deduplicate, and pick at least one success journey. Write one `test()` per journey outcome with status `automated`, which is one case in `scenarios.json`.
3. Walk the journey on the test environment with a browser before you write, and read the real roles, labels and test IDs from the page. Locators come from the page, not from the source code.
4. Search before you create. Search for page objects, fixtures and auth setup (`storageState`) that cover this journey. Paste the command and its hits, and reuse what fits.
5. Write the test with `getByRole`, `getByLabel` or `getByTestId` and web-first assertions such as `await expect(locator).toBeVisible()`. Assert every claim [checks.md](checks.md) asks for: what the user sees, and the saved record when the journey changes data. Do not assert a CSS class or an internal call. Wait on a condition; `waitForTimeout`, `networkidle` and `force: true` hide timing bugs.
6. Name steps as behavior: `test.step('Submit refund > should show the over-limit error', ...)`. Keep each test body straight-line. Cases with different data become separate `test()` calls from a data list.
7. Run it: `npx playwright test <spec> --retries=0 --trace=retain-on-failure`. Paste the summary. On a failure, open the trace before you edit.
8. Break it. Change the expected text or drop the user action and run step 7 again with `--expect fail`. It exits 0 only on a real failure; a skip prints `NOT RED`. When the test also checks the saved record, break that check in a second run. Revert, then paste each summary.
9. Prove stability: `npx playwright test <spec> --repeat-each=5 --retries=0`, then the whole folder once with the config's worker count. Paste both summaries.
10. Write the coverage file from [cases.md](cases.md). Run Finish from SKILL.md.

**Reply:** success journeys first, then the others automated, each with its case ID and what it asserts; cases covered, duplicate and not automated with the reason; the red and green runs from step 8, the repeat-each and folder summaries, trace or screenshot paths, files outside scope, review findings fixed and dismissed, the commit message, and every `skip:` line.
