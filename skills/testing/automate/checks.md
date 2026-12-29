# Checks: what each test must prove

## Turn the expected result into assertions

List each claim in the case's `expected` and in its scenario, and write one assertion per claim. A claim you cannot assert goes in the reply with the reason. A status code alone is never enough.

| Outcome | Assert |
|---|---|
| Any response | Status, and the response schema or the full error body |
| Success, read | The values the scenario names, compared with the source record. For a list: the row count or total, which rows, and the filter or order asked for |
| Success, data changed | The response values, then **Read the data back** through the API's read route or the database, and compare each changed field with what was requested. Check each side effect the scenario names, such as a balance, history row, audit row or message |
| Success, UI | What the user sees, then the saved record after a reload or through the API |
| Refused | The exact status and error, then that the target's data is the same as before the call |

A change that finishes later needs a wait on its final state with a time limit, not one early read.

## Make sure each assertion can fail

Ask of every assertion: if the service ignored the request, or returned nothing, would it still pass? Fix each one that would still pass:

- **Empty data.** Check the count before a loop over rows or accounts. `continue` for a missing session or row passes with no check: filter first, then skip with a reason when none is left.
- **Expected value taken from the response.** Take it from the requirement, the fixture you sent, or the database.
- **No-op.** Send a value that differs from the current one, and from the default.
- **Weak matcher.** Replace `not.toBeNull()`, `toBeTruthy()` and "status is 200 or 201" with the exact value.
- **Wrong reason.** A refused request is valid in everything except the rule under test, so a 403 case sends a valid body. It aims at an unknown ID or at data the test owns, and cleans up if the service wrongly accepts it.

## Keep the test safe in a full run

- **Races.** Read `workers`, `fullyParallel` and project `dependencies` in the Playwright config. Search the other specs for writes to the same record or table. When one can run at the same time, give this test its own data, exclude the changed records, or order the projects.
- **Live rows.** Do not compare a whole table that background jobs write, or a newest row still in progress. Pick finished rows, and leave out columns such as `updated_at`.
- **Cleanup.** Restore in `finally` or a fixture teardown, and check that it worked.
- **Shared state.** Build headers, bodies and responses inside each test. Pick fixed values, not random ones: a random choice tests an unnamed case.

## Keep the spec readable

- One case is one `test()` with a title that names the condition and outcome. List cases as data and call `test()` in the loop, never a loop over cases inside one test.
- Steps are in the test body. Request builders and assertions go where the repo keeps them, such as a service. A helper with users in two features goes in the shared folder.
- No `test.only`, and no leftover zero or placeholder test-management ID: the reporter can drop those results without failing the run. Ask the owner for the real ID.
