---
name: triage
description: Use when a Playwright test run has failed or flaky results and the user wants each failure classified as a product bug, test defect, flaky test, or environment/data issue and routed to the right next step, such as after a CI run or before filing defects, or invokes /triage.
argument-hint: "[report path, CI run, or PR number; default: the latest local Playwright report]"
---

# triage — sort a failed run before anyone acts on it

Read one test run and decide, for each failing or flaky test, why it failed and who acts next. Triage only. Do not edit tests, re-run tests, or file tickets: those belong to the next station, so every verdict stays traceable to the evidence it rests on.

## Inputs

1. **The run.** Prefer the Playwright JSON report (`--reporter=json`), with the trace, screenshot, and video paths it lists. A JUnit XML or HTML report works; say which fields were missing.
2. **The change.** The diff that triggered the run: the PR, or the merge base with the base branch through `HEAD`.
3. **The contract.** What the behavior should be. First the `scenarios.json` file that the `scenario` skill writes: find the test's file and title in the `<feature>-coverage.json` beside it, which `automate` writes, to get the case `id`, and through it the scenario's sources. One test can carry several case IDs when duplicates were merged. With no entry, match by the title and label the match `inferred`. Otherwise the API spec entry for each endpoint, or the story's acceptance criteria. When none is reachable, every verdict that depends on it is `TBD`.

Ask the user only for an input you cannot find.

## Workflow

1. **List the results.** Every test with status `failed`, `timedOut`, or `flaky` (failed, then passed on retry). Record the title, file, project, retry count, and first error line. Group tests that share the same error and step: triage the group once.
2. **Read the evidence for each group.** Open the trace at the failing step: the action, the locator, the network calls around it, and the console. Read the assertion's expected and actual values verbatim.
3. **Classify by the signals below.** Pick one category. When the signals conflict, take the category with the strongest signal and lower the confidence.
4. **Decide against the contract, not the code.** When the product's behavior differs from the assertion, open the contract:
   - The contract says what the test asserts → **product bug**.
   - The contract changed in this diff or a linked story, and the test still asserts the old behavior → **test defect** (stale assertion).
   - The contract is silent or missing → `TBD`, confidence low, send to the human gate.
   Never call a behavior change "the test is outdated" because the new code does it on purpose. Code is not the contract.
5. **Rate confidence** as `high`, `medium`, or `low`. Set `low` and route to the human gate when any of these hold: the contract is `TBD`; signals conflict; or the test covers money, balances, fees, permissions, or authentication.
6. **Write the output** below, then print the summary.

## Signals

| Category | Signals | Next station |
|---|---|---|
| **Product bug** | Wrong status code, value, field, or message against the contract; reproducible across retries; failing step touches code in the diff | invoke `defect` with the evidence |
| **Test defect** | Locator not found after a UI change in the diff; stale assertion after an intended contract change; test depends on another test's data or order | invoke `automate` to fix the test |
| **Flaky** | Passed on retry; timing or race in the trace (action before the element or response was ready); fails only in parallel | invoke `automate` (flaky playbook); add to the quarantine list |
| **Environment / data** | 5xx or timeout from a dependency outside the diff; `ECONNREFUSED`, DNS, or TLS errors; expired auth state; missing or consumed test data; slow testnet | report to the environment owner with the trace path |

## Output

Write `triage.json` beside the `scenarios.json` file, or at `docs/testcases/` when there is none. Never write it inside Playwright's `outputDir` (default `test-results/`): the next run empties that folder. When a `triage.json` from another run is there, name its `run` and any `human_gate: true` result in the summary before you replace it.

```json
{
  "run": "<report path or CI run URL>",
  "change": "<PR or commit range>",
  "results": [
    {
      "tests": ["<file> › <title>"],
      "category": "product_bug | test_defect | flaky | env_data | tbd",
      "confidence": "high | medium | low",
      "human_gate": true,
      "reason": "<one sentence: the signal that decided it>",
      "contract": "<scenarios.json#<case id>, file:line or document section, or TBD>",
      "evidence": { "error": "<verbatim>", "trace": "<path>", "screenshot": "<path>", "step": "<failing action>" },
      "next": "defect | automate | automate:flaky | env-owner | human"
    }
  ]
}
```

Then print the summary for a PR comment:

- **Verdict** — counts per category, and whether the run can merge (no product bug, no human-gate item open).
- **Human gate** — each `low` item with its reason.
- **Product bugs** — one line each, with the contract reference.
- **Everything else** — test defects, flaky tests, and environment issues, one line each.
- **Not triaged** — any test you could not read, and why.

Label each claim by its source: `verified` for what you read in the trace or report, `cited` for a contract reference, `inferred` for a judgment, `TBD` for what no input settles.
