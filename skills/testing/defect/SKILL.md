---
name: "defect"
description: Use when the user wants to document or file a defect from QA evidence such as text, screenshots, API responses, DevTools output, automation failures, triage results, or production monitoring.
model: sonnet
---

# defect — Jira bug ticket from QA evidence

Produce a developer-ready English Jira bug ticket that a developer can reproduce and fix without follow-up.

## Workflow

**Step 0 — Classify the source:**

- Text, screenshot, API response, DevTools output, or manual note: evidence is available; continue to Step 1.
- Local automation test failure: confirm it through Step 0a before drafting.
- `triage.json` from the `triage` skill, beside `scenarios.json` or in `docs/testcases/`: draft one ticket per result whose `category` is `product_bug`. Skip a result with `human_gate: true` until the user says a person approved it. Start from its `tests`, `evidence`, and `contract`, then confirm it through Step 0a: triage reads the report and does not re-run tests. List every skipped result and every other category in one line each, and draft none of them.

**Step 0a — Confirm an automation-sourced defect:**

Reproduce the failure yourself before drafting:

1. Run the failing test and capture the actual error or stack verbatim. For a Playwright test, add `--output=<scratch folder> --reporter=line`, so the run does not delete or overwrite the report, traces and screenshots of the triaged run.
2. Record whether it is deterministic or intermittent; include the observed rate in Frequency.
3. Localize the failure to product code or test code. Before calling it a product defect, find the source that owns the expected behavior and quote the line that defines it:
   - **From `scenarios.json#<case id>`:** open that case, then follow its scenario's `sources` to the document. The JSON file points to the source; it is not the source.
   - **Business value**, such as an amount, fee, limit, rounding, state, or who may act: the requirement or the product owner's confirmation. Do not require an API contract for it, and a technical design alone does not settle it.
   - **Technical value**, such as a status code, schema, default, filter, or error format: the endpoint's API contract, or the technical design when it defines the response. A storage document says what is stored, not what the endpoint returns, and a default or filter in the contract can hide valid rows on purpose.
   - **`work: behavior-preserving` in `scenarios.json`:** the behavior of the version before the change, named by version or commit.

   When two sources disagree or none defines the behavior, the expected result is `TBD` with its owner. Say so and stop: invoke `questions`.

Continue only with a confirmed product defect. Flaky / selector / test-data / stale-assertion failures are test fixes — say so and stop. Use [Automation-sourced Bugs](REFERENCE.md#automation-sourced-bugs--triage-before-filing) for the triage table and confirmation criteria.

**Step 1 — Extract facts and resolve required gaps:**

- Capture the affected feature or page, actual and expected behavior, environment, severity, and frequency.
- Ask only for genuinely missing facts; ask for an unclear severity or environment before drafting. Infer every supported fact from clear screenshots or other evidence.

**Step 2 — Write the ticket in this ten-section structure:**

1. **Title** — `[Exact Feature/Page/Endpoint] Short specific summary`
   - FE: `[Portfolio Overview - Filter Dropdown] Selected filter resets on page refresh`
   - BE: `[GET /api/v1/portfolio/summary] Returns stale data when coin filter is changed`
   - Use an exact feature, page, or endpoint tag; `[UI]`, `[API]`, and `[Backend]` need an exact replacement.

2. **Environment** — use the FE or BE table in [Environment Tables](REFERENCE.md#environment-tables).

3. **Description** — 2–4 sentences covering the feature, failure, evidence, and scope.

4. **Steps to Reproduce** — numbered steps that anyone can follow with zero prior context.

5. **Expected Result** — state the expected behavior and relevant field names or endpoints. Cite the source that owns it, as found in Step 0a: the requirement or confirmation for a business value, the endpoint contract for a technical one. Name the document and section, not only a `scenarios.json` ID.

6. **Actual Result** — include exact errors, observed API calls, and silent failures.

7. **Impact / Severity** — use the table and severity guidance in [Severity Selection](REFERENCE.md#severity-selection).

8. **Root Cause** — state a confirmed or suspected layer, specific detail, and suggested fix; use `likely` or `possibly` for a hypothesis. Select the issue type with [Issue Type Definitions](REFERENCE.md#issue-type-definitions).

9. **Attachments** — table every piece of evidence; otherwise write: `No attachments provided. QA to attach before filing.`

10. **QA Note** — a `> **QA Note:**` block (no emoji) covering regression scenarios, edge cases, and related components.

Before presenting, apply [Tone Contract](REFERENCE.md#tone-contract) and complete its [Quality Checklist](REFERENCE.md#quality-checklist).
