---
name: clinic
description: Use when the user asks where a feature stands in the QA flow, what to run next, which gate is waiting on a person, or invokes /clinic. Reads the handoff files from scenario, mindmap, automate and triage and names the next station; runs nothing.
argument-hint: "[feature name or scenarios.json path; default: every scenarios.json in the project]"
---

# clinic — where a feature stands and what to run next

Read the handoff files of one feature, say which station is done, stale, waiting at a gate, or not started, and name the one station to run next with its exact input. Read-only: do not run a station, edit a file, commit, push, or open a pull request. The user starts every station.

## Stations and their files

| Station | Reads | Writes |
|---|---|---|
| Spec review — the `questions` skill | specs | questions in chat, and as callouts in local Markdown specs |
| Test design — the `scenario` skill | specs | `<feature>-scenarios.json` |
| Mind map — the `mindmap` skill | `scenarios.json` | `<feature>-usecase-map.md` and `.xmind` beside `scenarios.json` |
| Automation — the `automate` skill | `scenarios.json` | specs, and `<feature>-coverage.json` beside `scenarios.json` |
| Test run — the user | specs | Playwright JSON report |
| Triage — the `triage` skill | report, diff, `scenarios.json` | `triage.json` beside `scenarios.json` |
| Defect — the `defect` skill | `triage.json` | tickets in chat |

## Workflow

1. **Find the feature.** Use the feature or path the user names. Otherwise list every `*-scenarios.json` in the project (`docs/testcases/` first) and report each one. Find the specs it came from through its `sources`; read them in the project or the folder the user names.
2. **Read each station's state.** Spec review and Defect answer in chat and leave no file. Mark each `unknown` unless this conversation shows it was done, and never guess from the other files.
   - **Test design:** count scenarios by `type`, cases in all, and cases whose `expected` is `TBD` or `observed: true`. A source whose file or ticket changed after its `updated` date makes the file **stale**.
   - **Mind map:** read the `<feature>-usecase-map.md` beside `scenarios.json`. It is **stale** when it is older than `scenarios.json` or a case `id` has no `@<case id>` label in it. Count the cases it shows and the ones it lacks.
   - **Automation:** read the `<feature>-coverage.json` beside `scenarios.json`, and check that each `test` it names exists in the specs. Count its cases by `status`, and list each `not-automated` case with its `reason`. List the ready cases with no entry or whose test is gone: a case is ready when its scenario is `explicit` and its `expected` is neither `TBD` nor `observed: true`.
   - **Test run:** find the newest Playwright JSON report (the `json` reporter's `outputFile` in the Playwright config, or `test-results/results.json`). Count passed, failed, flaky. The report is **stale** when any spec or product-code file changed after it, committed or not. Compare file modification times, such as `find <spec folder> <product code> -type f -newer <report> -not -path '*/node_modules/*'`, not commit dates: a commit made after the run changes no content. A deleted file in `git status --porcelain` also makes it stale. When the product code is not in reach, say so under Not checked.
   - **Triage:** read the `triage.json` beside `scenarios.json`. One older than the report is **stale**. Count results by `category`, and those with `human_gate: true`.
   - **Defect:** `not needed` when a current `triage.json` has no `product_bug` result.
3. **Mark the gates.** **Gate 1** waits until the user approves the scenario file in this conversation, read as its mind map, even when nothing in it is open. List its open items: any scenario that is `inferred` or `tbd`, any case whose `expected` is `TBD` or `observed: true`, and any scenario with `basis: business` with no source of kind `requirement` or `confirmation` (for `work: behavior-preserving`, a `current-behavior` source also counts). Name each one and its `owner`. The user may approve with items open; those cases stay out of automation. **Gate 2** waits while any triage result has `human_gate: true`: name each one and its `reason`. A gate is passed only when the user says so in this conversation.
4. **Name the next station.** The first station, in table order, that is missing or stale and whose inputs are ready. Gate 1 sits between Mind map and Automation, and Gate 2 between Triage and Defect. When a gate blocks it, the next step is that gate's decision, not a station. When the user or an owner has answered an open item, the next step is to invoke `scenario` to record the answer. Ask the user about an `unknown` station only when the next step depends on it: Spec review when there is no `scenarios.json`, Defect when a current `triage.json` has a `product_bug` result. Give the skill and its exact input, such as `invoke triage with test-results/results.json`.

## Output

- **Feature** — the `scenarios.json` path and its sources with dates.
- **Stations** — one line each: `done`, `stale (<why>)`, `waiting at Gate N`, `not started`, `not needed`, or `unknown (leaves no file)`, with its counts.
- **Gates** — each open item with its owner or reason.
- **Next** — one station or one decision, with the exact command or question.
- **Not checked** — any file you could not find or read.

Label each count `verified` (read from a file) and each staleness call `inferred` with the dates it rests on.
