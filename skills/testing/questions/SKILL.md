---
name: questions
description: Use when the user wants a design, API specification, sequence diagram, or requirements document reviewed for gaps and ambiguities and answered as pinpointed questions for its authors, marked in the notes as highlights and question callouts, such as before refinement or test design, or invokes /questions.
argument-hint: "[document path, link, or pasted text]"
---

# questions — pinpointed questions on a design or spec

Review the supplied documents through a QA lens and return questions for their authors. Each question points at the exact spot it comes from. Return questions only; derive test scenarios with the `scenario` skill.

Return at least two questions, and aim for three or more. Never pad the list. When a full pass finds fewer than two real questions, return the ones you found and list the areas you checked and found complete.

## Workflow

1. **Check for the grooming brief.** Look for a brief of these same documents, at their current versions, in this conversation or in a saved note beside them. When you find one, name it and take its **Unclear spots** into step 3. When there is none, or it covers an older version, invoke `grooming` and stop there. Go on only after the user has answered its brief. This holds when another skill sent you here too.
2. **Read every supplied document in full**: designs, API specs, sequence diagrams, acceptance criteria, and their linked references. Note each document's name and version or date.
3. **Look for what a test cannot be written without.**
   - **Undefined results:** error status, error code, and message; empty, null, and omitted values; defaults.
   - **Limits:** minimum and maximum, length, precision and rounding, currency, time zones, and date formats.
   - **Allowed values:** enums, case sensitivity, required versus optional, and pagination and sorting.
   - **Contradictions:** between sections, between the spec and a diagram, and between the text and an example payload.
   - **Flow and state:** missing transitions, retries, timeouts, idempotency, concurrency, async callbacks, ordering, and partial failure or rollback.
   - **Access:** roles, ownership, rate limits, and personal data.
   - **Vague words:** "valid", "appropriate", "should", "fast", "usually", "etc.". Ask for the number or the rule.
   - **Testability:** how a result is observed, test data and environment needs, feature flags, and backward compatibility.
4. **Check before you keep a question.** Try to answer each one yourself from the supplied documents and the tasks, designs, and specs they link to or that sit beside them. Read rules, formulas, queries, tables, acceptance criteria, and QA notes, not only the section the question came from. Work the example in "Why it matters" through those rules. Then sort it:
   - **Answered** — the documents give one result. Write the answer with its source and do not send the question.
   - **Partly answered** — keep only the part that is missing, and say what the documents already settle.
   - **Answered, but the result looks wrong** — such as a message that would mislead a reader. Keep it as "The document says X. Is that intended?"
   - **Contradiction** — two documents answer it differently. Keep it and cite both places.
   - **Not answered** — keep it for the author or PO.

   Only a document counts as an answer. A guess, a likely default, or what the code does today does not.
5. **Rank the questions.**
   - **Blocking** — no expected result or test can be written until it is answered.
   - **Important** — a test can be written, but its assertion may be wrong.
   - **Minor** — wording or completeness that does not change a test.
   
   Lead with Blocking. Return at most 10 unless the user asks for all, and give the count of the rest.
6. **Update the notes on every run.** Add or update the highlight, link, and callout of every question in the supplied local Markdown files, as in [Marks in the notes](#marks-in-the-notes). Do it without asking, on later runs, and when the user gives an answer in chat. When the source is a link and the project holds a Markdown copy of it, mark the copy. When the only source is a link, a PDF, pasted text, or a file the project's rules make immutable, say that nothing was marked and why.
7. **Offer the next step.** When the service code or a test environment could show the current behavior, say so and offer the `probe` skill. Its answer is observed behavior, so the question still goes to the author.

## Output

Number and send only the questions that stay open. Answered ones do not count toward the minimum of two.

Write the questions in the language of the source documents unless the user asks for another.

```
### Q1. <one-sentence question> — Blocking
- **Where:** <document> › <section, endpoint, field, or diagram step> (line or page when known)
- **Quote:** "<the exact text the question is about>"
- **Why it matters:** <the test or behavior that depends on the answer>
- **Options:** (a) <one plausible answer>; (b) <another>
- **Ask:** <the owner the document names, or the role: PO, backend, design>
```

Use **Options** to make each question quick to answer. Leave it out when you cannot name a plausible answer. For a contradiction, give both places under **Where** and both quotes.

### Wording

The reader may not have the document open, and English may not be their first language. They must understand the question on the first read.

- **Ask one thing in one short sentence**, about 15 words. Split a question that joins two with "and" or "or".
- **Say what a person does and what happens next.** Name the page or action, such as "the login page". Keep endpoint numbers, field names, and error codes for **Where** and **Options**.
- **Make "Why it matters" a small example** with a person and real values, in at most two short sentences. Then say what is unclear.
- **Write each option as a full result** the author can pick without more reading.
- **Use everyday words**, and the document's own name for each thing. Explain a technical term in a few words or leave it out.

Hard to read:

> In which order are the approval checks run when more than one fails?
> **Why it matters:** If the first Admin resends with `WAITING_FIRST_APPROVAL`, both conditions are true.

Easy to read:

> What error does an Admin see when they approve the same request twice?
> **Why it matters:** Ann approves a request, then clicks Approve again on the old page. Two errors fit, and the spec does not say which one she gets.
> **Options:** (a) "This request has changed" (409 `access_request_closed`); (b) "Another Admin must approve" (403 `second_admin_required`)

Before you send, read each question alone, without its other lines. Rewrite it when it is not clear by itself.

## Marks in the notes

Mark every question you kept, including the ones past the first 10. Do not add a callout for a new question the documents answered; list it in chat.

```markdown
| `reason` | string | Yes | ==1 to 500 characters== [[#^<topic>-q3\|Q3]] |

> [!question] Q3 (Blocking): <one-sentence question>
> **Why it matters:** <the test or behavior that depends on the answer>
> **Options:** (a) <one plausible answer>; (b) <another>
> **Ask:** <owner or role>
> **Answer:** open

^<topic>-q3
```

- **Add only**, except inside your own earlier callouts. Wrap the exact quote in `==`, and insert its link and the callout. Never reword, move, or delete the author's text. Edit no file the user did not supply, except the Markdown copy of a supplied link, and to follow the project's own logging rule.
- **Highlight inside one table cell or one line.** Never put `==` in a code block, frontmatter, or across a `|`. For a quote in a code block, add only the callout and quote the text in it.
- **Link every highlight to its question.** Put the link straight after the closing `==`, before any punctuation: `==quote== [[#^<topic>-q3|Q3]]`. Callouts sit below the whole list or table, so without the link a reader cannot tell which question a highlight belongs to. Write `\|` inside a table. When the full callout is in another note, write `[[<note>#^<topic>-q3|Q3]]`. A quote that raises two questions gets both links.
- **Put the callout after the whole paragraph, list, or table** that holds the quote, with a blank line on each side. A callout between two rows breaks the table.
- **Use the same number as in chat.** Give each callout a block id, `^<topic>-q<number>`, on its own line after a blank line.
- **For a contradiction, highlight both places.** Put the full callout at one. At the other, when it is also a supplied document, add the title and `> Details and answer: [[<note>#^<topic>-q3]]`.
- **On a later run, update the marks already there.** Keep their numbers and answers, continue the numbering, and do not ask the same question twice. Add the link to any highlight that has none. Check each `open` one again with step 4. When it is answered, replace `open` with `<answer>. Source: [[<note>]] › <section>`. When it is partly answered, narrow the question, keep it `open`, and move its highlight and link when the missing part is in other text. Record an answer the user gives in chat with who gave it and the date as its source. Never change an answer a person wrote.
- **Check the result.** Compare each file with a copy made before the edit: with the `==`, links, and callouts removed from both, they must be equal. Then confirm that every highlight has a link, every link opens a callout with that number, and every question has a highlight unless its quote is in a code block.

End the chat reply with:

- **Answered by the documents** — each question you closed, its answer, and the document and section that gives it.
- **To send** — the open question numbers, grouped by who answers: author, PO, or another owner.
- **Marked** — each file changed and its question numbers, and that the marks are only in these files. Authors who read another copy, such as Confluence or Jira, do not see them.
- **Checked and complete** — the areas from step 3 that need no question.
- **Not reviewed** — any document or link you could not open.
