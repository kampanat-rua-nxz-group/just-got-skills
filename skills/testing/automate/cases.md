# Cases: select, deduplicate, record

Load the cases from `scenarios.json` (the file the `scenario` skill writes), TestRail or the mind map. Then sort every case before you write a test. Show the user the sorted list and continue; wait only when a rule below says to ask.

## Select

Give each case one status:

| Status | When |
|---|---|
| `automated` | It has a source and an expected result, and the test environment can set up its state and show its outcome |
| `covered` | An existing test sends the same request or journey and checks the same outcome. Name that test |
| `duplicate` | It repeats another case in this list. Name the case you keep |
| `not-automated` | Anything else. Give the reason and what would unblock it |

- **Take success first.** Every endpoint or journey in scope gets at least one success case, plus one for each distinct success outcome the source names, such as each network or each role that may act. When the source has none, propose it from the requirement or the API contract. When neither states the outcome, ask the owner now; do not finish with error cases alone.
- **Changing data does not make a case `not-automated`.** Give the test its own data, or save the state first and restore it in `finally`. Ask the user before a success case that spends real money or cannot be undone.
- **An unknown result keeps a case out.** The status is `not-automated` when its scenario is not `explicit`, or its `expected` is `TBD` or `observed: true`. Invoke `probe` for a success case held back this way.
- **Write only tests that run.** A case you cannot run becomes a `not-automated` line, not a skipped test.

## Deduplicate

Compare what each case sends after the code runs, not how the case is written. Two cases are duplicates when the resolved request (method, path, headers, query, body), the caller's role and the starting state are the same.

- Resolve string building, defaults and trimming first. `"Bearer "`, `"Bearer " + ""` and `Bearer ''` all send an empty token: keep one. HTTP drops spaces at the end of a header value, so `"Bearer "` and `"Bearer"` are also one case.
- JSON drops `undefined`. A row whose value is missing from the data file sends the same body as "field is omitted".
- The same input under two titles, or in both the business and the validation file, is one case.
- Keep apart inputs that reach different rules: omitted, `null` and `""` in a body; at, below and above a limit; one case per role.

Keep the case with the clearest title. When two duplicates expect different results, the source contradicts itself: ask the owner.

## Record

When the cases came from `scenarios.json`, write `<feature>-coverage.json` beside it, with one entry for every case. `triage` and `clinic` read it to match a test to its case, so update it when you rename or move a test.

```json
{
  "feature": "<feature>",
  "cases": {
    "<case id>": {
      "status": "automated | covered | duplicate | not-automated",
      "test": "<file> › <full test title>, or null",
      "reason": "<kept case ID for a duplicate; reason and what would unblock it for not-automated; else empty>"
    }
  }
}
```

A `duplicate` entry carries the test of the case you kept. Case IDs stay out of the specs: no `case` annotation, no ID in a title or comment. The title says what the case is. Keep annotations the repo itself requires, such as its test-management hook.
