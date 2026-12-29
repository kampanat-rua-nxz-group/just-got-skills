# Test design playbook

Use when scenarios from this skill become test cases: for a test-management tool, a mind map, or automation.

**You own traceability. Every case points at a requirement, and every expected result has an owner.**

Copy these steps into the session's task list before step 1, in this order. A step you skip stays in the list as `skip: <reason>`.

1. Pin the sources. List each ticket, note and design document with its last-updated date and its kind: requirement, design, confirmation, or current behavior. When the work adds business behavior and no requirement or confirmation exists, say so before step 2: every business value will be `TBD`. When a ticket is newer than the local copy you were given, refresh the copy or tell the user before you read on.
2. Read the existing coverage. Read the test-management section the user names, or ask for an export when you cannot reach it. Search the existing specs for the endpoint or feature, such as `rg -l "<endpoint or feature>" <spec folder>`. List the cases and specs that exist.
3. Find the gaps in the sources: invoke `questions`. A case that depends on a Blocking question stays `TBD`.
4. Derive scenarios with the workflow in [SKILL.md](SKILL.md). Each carries a source reference and a type: explicit, inferred or TBD.
5. Dedupe against step 2. Drop a scenario that an existing case covers, and name that case. Then split each remaining scenario into test cases by [Case design](#case-design): one case per equivalence class, boundary, state, or rule combination, each with its own data and expected result.
6. Check each case's expected result twice. A wrong system response makes it fail, and it names only what a user or caller can observe.
7. Fill the `TBD` results the system can answer: invoke `probe`. Each stays `@observed` until its owner confirms it.
8. Hand off. Write the [scenario file](#scenario-file), then invoke `mindmap` with its path so the user can review the cases as a map. After the user approves the map, invoke `automate` with the scenario file's path. Create test-management cases only when the user asks.

**Reply:** sources with their dates, cases added, cases dropped as duplicates with the existing case ID, open questions, `@observed` values waiting for their owner, and every `skip:` line.

## Scenario file

Save `<feature>-scenarios.json` beside the project's existing test-case files, or at `docs/testcases/` when there are none. It is the contract that `automate` writes tests from and `triage` judges failures against. It has two levels: a **scenario** says what to test and where the rule comes from; its **cases** say how, with exact data and an expected result. Keep every `id` stable: add new IDs, never renumber. Use the test-management case ID as a case `id` when one exists.

```json
{
  "feature": "<feature>",
  "work": "behavior-change | behavior-preserving",
  "sources": [{ "name": "<ticket or document>", "kind": "requirement | design | confirmation | current-behavior", "updated": "<YYYY-MM-DD>" }],
  "scenarios": [
    {
      "id": "<FEATURE>-<NN>",
      "title": "<condition and outcome>",
      "sources": ["<source name> § <section, endpoint and field, or diagram step>"],
      "basis": "business | technical",
      "type": "explicit | inferred | tbd",
      "priority": "high | medium | low",
      "owner": "<who confirms a TBD, inferred or observed value>",
      "covered_by": "<existing case ID, or null>",
      "cases": [
        {
          "id": "<FEATURE>-<NN>-<NN>",
          "technique": "equivalence | boundary | state | decision | role | error",
          "preconditions": "<state and test data>",
          "steps": ["<action or request with exact values>"],
          "expected": "<what a user or caller observes, or TBD>",
          "observed": false
        }
      ]
    }
  ]
}
```

`observed: true` marks a value from `probe` that its owner has not confirmed yet.

A scenario with `basis: business` is `explicit` only when one of its sources has kind `requirement` or `confirmation`. Otherwise it is `tbd`, with the product owner as `owner`. The exception is `work: behavior-preserving`, where a `current-behavior` source is enough. A `basis: technical` scenario may rest on a `design` or `current-behavior` source.

Set `work` to `behavior-preserving` only when the ticket or the user says the work is a refactor, migration, internal API change, or upgrade that adds no business behavior. Then capture each value from the version before the change, name that version or commit in the `current-behavior` source, and set `observed` to `false`. A current value that conflicts with a requirement stays `TBD`: invoke `questions`.

A case is ready to automate only when its scenario is `explicit` and its `expected` is neither `TBD` nor `observed: true`.

## Record a confirmed answer

Use when the user brings an owner's answer or a changed document. Change only the scenarios and cases it settles.

1. Check who answered. A business value needs the product owner or a requirement. An answer from anyone else leaves the scenario `tbd`.
2. Add the answer to the file's `sources`: kind `confirmation`, a name that says who confirmed it and where, and the date. For a changed requirement or design, update that document's `updated` date instead. Cite the source in the scenario's `sources`.
3. Set the case's `expected` to the confirmed value and `observed` to `false`. When the owner rejects an observed value, write the value they gave, or `TBD` when they gave none.
4. Set the scenario's `type` to `explicit` when its rule is now stated by a source its `basis` allows. A case the answer does not cover keeps its `TBD` or `observed: true`.
5. Look up each changed case `id` in the `<feature>-coverage.json` beside the file, which `automate` writes. When a test exists and its expected value changed, name it and offer `automate`.
6. When the feature has a mind map, invoke `mindmap` to redraw the changed cases.

**Reply:** each changed case with its old and new `expected`, the source added, and the items still open. Recording an answer does not pass Gate 1; the user does.

## Case design

Derive cases from what the sources state. A value no source gives stays `TBD`; never fill it with an assumption.

- **Equivalence:** one case per class of input that the rule treats the same.
- **Boundary:** for each limit, a case at the limit, just below, and just above.
- **State:** one case per allowed transition, and one per forbidden transition the sources name.
- **Decision:** when two or more conditions combine, one case per combination that changes the outcome.
- **Role:** when access depends on role, one allowed and one denied case per role the sources name.
- **Error:** for an API, cover the documented errors: missing or invalid field, unauthorized, not found, duplicate or conflicting request.

Ask of every scenario: what if the input is missing, the dependency is down, the action is repeated, or the list is empty?

Priority: `high` for money, balances, data integrity, security, permissions, and the main success path; `medium` for errors and edge cases users meet often; `low` for cosmetic or rare cases.

Before the handoff, check: every requirement or acceptance criterion has at least one scenario; every key input has at least one negative case; preconditions name exact state and data; no expected result says "works" or "shows correctly".
