# API test playbook

**You own the contract. The test proves what the service returns, not what the test sent.**

1. Run Start from [SKILL.md](SKILL.md).
2. Sort the cases with [cases.md](cases.md): select, deduplicate, and pick at least one success case per endpoint. From `scenarios.json`, write one `test()` per case with status `automated`.
3. Search before you create. Search the support, spec and schema folders for the path or operationId, such as `rg -n "<path or operationId>" <support> <specs> <schemas>`. Paste the command and its hits. Reuse the service method, schema and fixture that exist, or say in one line why a hit does not fit. When the endpoint's path key is missing from the env defaults file, add it now (see [SKILL.md](SKILL.md)).
4. Name the data shape. Write or reuse the response schema from the API contract, not from a captured response. Decide strict or passthrough for unknown fields from the contract and say which. A field the contract does not define becomes a question for its owner: invoke `questions`.
5. Write one success case end to end, with every assertion [checks.md](checks.md) asks for: each claim in the scenario and in `expected`, and the saved data when the call changes any.
6. Run it: `npx playwright test <spec> --retries=0`. Paste the summary. On a failure, read the first error before you change anything.
7. Break it. Change the expected business value in the assertion and run step 6 again with `--expect fail`. It exits 0 only on a real failure; a skip prints `NOT RED`. When the test also reads saved data back, break that check in a second run. Revert, then paste each summary.
8. Add the remaining cases as data rows, one `test()` per row, each checked against [checks.md](checks.md). Break one row of each new kind of assertion as in step 7. Mock only a dependency the test environment cannot reach, with a one-line reason beside the mock.
9. Prove stability: `npx playwright test <spec> --repeat-each=5 --retries=0`. Paste the summary.
10. Write the coverage file from [cases.md](cases.md). Run Finish from SKILL.md.

**Reply:** success cases first, then the other cases automated, each with its case ID and what it asserts; cases covered, duplicate and not automated with the reason; the red and green runs from step 7, the repeat-each summary, files outside scope, review findings fixed and dismissed, the commit message, and every `skip:` line.
