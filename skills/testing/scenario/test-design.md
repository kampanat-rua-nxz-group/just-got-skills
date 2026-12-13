# Test design playbook

Use when scenarios from this skill become test cases: for a test-management tool, a mind map, or automation.

**You own traceability. Every case points at a requirement, and every expected result has an owner.**

Copy these steps into the session's task list before step 1, in this order. A step you skip stays in the list as `skip: <reason>`.

1. Pin the sources. List each ticket, note and design document with its last-updated date. When a ticket is newer than the local copy you were given, refresh the copy or tell the user before you read on.
2. Read the existing coverage. Read the test-management section the user names, or ask for an export when you cannot reach it. Search the existing specs for the endpoint or feature, such as `rg -l "<endpoint or feature>" <spec folder>`. List the cases and specs that exist.
3. Find the gaps in the sources: invoke `questions`. A case that depends on a Blocking question stays `TBD`.
4. Derive scenarios with the workflow in [SKILL.md](SKILL.md). Each carries a source reference and a type: explicit, inferred or TBD.
5. Dedupe against step 2. Drop a scenario that an existing case covers, and name that case. Merge scenarios that differ only by a value in the same equivalence class into one case with a data table.
6. Check each expected result twice. A wrong system response makes it fail, and it names only what a user or caller can observe.
7. Fill the `TBD` results the system can answer: invoke `probe`. Each stays `@observed` until its owner confirms it.
8. Hand off. For a mind map, invoke `mindmap`. To automate, invoke `automate`. Create test-management cases only when the user asks.

**Reply:** sources with their dates, cases added, cases dropped as duplicates with the existing case ID, open questions, `@observed` values waiting for their owner, and every `skip:` line.
