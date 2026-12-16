---
name: weekly
description: Draft the weekly team progress note for the vault from merged and open PRs, daily logs and plan status.
disable-model-invocation: true
argument-hint: "[YYYY-MM-DD..YYYY-MM-DD]"
model: sonnet
---

# weekly

A first draft of the lead's weekly team note. It reports work items. People appear as owners of items and nowhere else: assessing a person is the lead's job, done by hand.

## Steps

1. **Window and target.** Window is the last Monday to Friday unless the arguments give dates. Target is the folder that holds earlier weekly notes (search the vault for `team-weekly`). No earlier note: ask the user where, suggesting `03_Areas/team-weekly/`. Done when the dates and the target path are confirmed.
2. **Gather, read-only.** Done when every source below is listed as "N items" or "no data":
   - Each repo under `~/Sandbox/Work/` with a GitHub remote: `gh pr list --state merged --search "merged:>=<start>" --json number,title,author,mergedAt,url`, and the same with `--state open`.
   - Vault daily logs in `01_Daily/` inside the window.
   - Plans under `02_Projects/*/plans/` whose frontmatter has `status: blocked` or an `updated` date inside the window.
3. **Draft the note** with these sections, one line per item (item, owner, link):
   - Shipped
   - In progress
   - Blocked, with what unblocks it
   - Next week
   A section with no source data says `no data: <what was missing>`.
4. **Leave the lead's part blank.** End the note with three unanswered headings for the user to fill by hand: `Risk we accepted this week`, `What we did not test`, `Who needs help`.
5. **Write the note** to the confirmed path, following the vault's naming and frontmatter rules (`obsidian-vault` skill). Done when the file exists and its path is reported.
