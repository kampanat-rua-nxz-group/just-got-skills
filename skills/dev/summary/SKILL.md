---
name: summary
description: "Use when the user asks for a summary of a branch or change to send to an executive or management officer on Slack, or says 'summarize for management', 'exec summary', 'Slack update for leadership'. Returns bullets only, in plain easy words."
model: haiku
---

# summary

Internal skill. Turns the current branch into a short Slack update for an executive or management reader who is not an engineer. Output is bullets only, in plain words. Read-only: never run `git add`, `git commit`, `git push` or `gh pr create`.

## Workflow

1. Find the base branch. Use the one the user names. Otherwise try `main`, then `master` (`git show-ref --verify --quiet refs/heads/main`). If neither exists, ask.
2. Gather intent from git only:
   - `git log --format='%h %s%n%b' <base>..HEAD`
   - `git diff --stat <base>...HEAD`
   - Read the full text diff, `git diff <base>...HEAD`, every time. Commit messages list only what the author chose to mention. Skip binary files such as images. For a large diff, save it to the scratchpad and read it in parts.
3. Translate the change into business impact. Ask of each item "what does this mean for risk, customers, cost or schedule?"
4. Replace every hard word with a plain one before returning.

## Output rules

Follows the Communication standard in the repo's `standards.md` for leadership messages.

- Return bullets only. No heading, no preamble, no closing line, no code fence unless the user asks.
- Total under 80 words. Bullet 1 is a bold one-line TL;DR. Then 2 to 4 bullets in Slack mrkdwn.
- Keep product names, JIRA keys and PR numbers.
- Strip function names, file paths, commit SHAs, line numbers, package names and version numbers. Say "supporting software" instead of naming a package.
- Cover, in this order and only where known from git: what changed and why it matters, risk if not done, current status, what is needed from the reader (a decision, an approval, nothing).
- Status bullet says what has and has not been checked. If tests or release were not checked in this session, say "not checked yet" and do not imply they passed.
- Never include secrets, customer data, wallet addresses or hostnames.
- If a fact is not in the commits or diff, leave it out or ask. Do not infer.

## Plain language rules

- Write for a smart reader who has never opened the code. A first read must be enough.
- Use short sentences. One idea each.
- Use everyday words. Say what happened, then why it matters, in cause and effect order.
- Lead with the effect on the business or users, then the cause.
- Swap jargon for plain words. If a technical term must stay, add a few words of meaning the first time.

| Avoid | Say instead |
|-------|-------------|
| remote code execution, RCE | attackers could take control of our servers |
| vulnerability, advisory, CVE | security flaw |
| dependency, package, library | supporting software |
| upgrade, bump | update |
| patch (verb) | fix |
| lint, typecheck, CI | automatic code checks |
| build, deploy | prepare the release, release |
| branch, PR | proposed change, review request (keep PR numbers) |
| regression | something that used to work breaks |
| lockfile churn | many automatic file changes |
| critical, high, moderate (severity) | most serious, serious, medium (or just "serious") |

- Prose rules from `~/.claude/rules/no-ai-writing-patterns.md` apply: no em dashes, no colon connectors mid-sentence, no filler, no promotional wording.

## Example shape

- *We fixed a serious security flaw. A review is needed before release.*
- The flaw let attackers take control of our web app servers. We updated Next.js, the tool our web app is built on, to close it.
- We also fixed other security flaws in supporting software, and a small problem that stopped our automatic code checks.
- Customers will see no change.
- Status. Waiting for an engineer to review. Tests not checked yet. Nothing for you to decide now.
