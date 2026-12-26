# API test playbook

**You own the contract. The test proves what the service returns, not what the test sent.**

1. Run Start from [SKILL.md](SKILL.md).
2. Load the cases from TestRail, the mind map or the `scenarios.json` file that the `scenario` skill writes. From `scenarios.json`, write one `test()` per case. A case without a source or an expected result stays out, marked `TBD`, and so does a case whose scenario is not `explicit` or whose `expected` is `TBD` or `observed: true`. Give each `test()` the annotation `{ type: 'case', description: '<case id>' }`, so `triage` can find its contract in the report.
3. Search before you create. Search the support, spec and schema folders for the path or operationId, such as `rg -n "<path or operationId>" <support> <specs> <schemas>`. Paste the command and its hits. Reuse the service method, schema and fixture that exist, or say in one line why a hit does not fit.
4. Name the data shape. Write or reuse the response schema from the API contract, not from a captured response. Decide strict or passthrough for unknown fields from the contract and say which. A field the contract does not define becomes a question for its owner: invoke `questions`.
5. Write one case end to end. Assert the status, the schema, and each business value the requirement names, such as an amount, a state or an error code. Take each expected value from the requirement, and assert on what the service returns rather than on data the test sent.
6. Run it: `npx playwright test <spec> --retries=0`. Paste the summary. On a failure, read the first error before you change anything.
7. Break it. Change the expected business value in the assertion and run step 6 again with `--expect fail`. It exits 0 only on a real failure; a skip prints `NOT RED`. Revert, then paste both summaries.
8. Add the remaining cases as data rows, one `test()` per row. Mock only a dependency the test environment cannot reach, with a one-line reason beside the mock.
9. Prove stability: `npx playwright test <spec> --repeat-each=5 --retries=0`. Paste the summary.
10. Run Finish from SKILL.md.

**Reply:** cases automated with their TestRail or case IDs, the red and green runs from step 7, the repeat-each summary, files outside scope, review findings fixed and dismissed, the commit message, and every `skip:` line.
