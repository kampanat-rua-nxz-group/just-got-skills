---
name: grooming
description: Use when the user wants a task, ticket, or story and its design summarized and explained to them before they review it, such as to prepare for a grooming or refinement session or before running the questions skill, or invokes /grooming.
argument-hint: "[ticket, document path, link, or pasted text; several allowed]"
---

# grooming — understand the task and its design before questioning it

Read a task and its design, then brief the user in chat so they can follow the grooming session without opening the documents. Explain what the documents say. Do not review them: finding and ranking gaps is the job of the `questions` skill, which runs next.

Read-only: edit no file, ticket, or design.

## Workflow

1. **Find the task and its design.** Start from what the user gave. Follow its links, and look in the same folder and the project's design folder for the other half: the design for a task, or the task for a design. When several designs could match, name them and ask which one. When there is no design, say so and brief the task alone.
2. **Read each document in full**, including diagrams, tables, and example payloads. Note its version or date. List any link you could not open; never fill its content in from memory.
3. **Match the task to the design.** For each acceptance criterion, find the part of the design that delivers it. Note a criterion with no design, and a design part that no criterion asks for.
4. **Write the brief** as below. Give each fact its source, `<document> › <section>`. Mark anything you concluded yourself as `inferred`, and anything the documents leave out as `not stated`.
5. **Stop and hand over.** Ask whether the brief matches the user's understanding and whether to go on to questions. On a yes, invoke `questions` with the same documents and the **Unclear spots**. Do not start it before the user answers.

## Output

Aim for one screen, about 400 words without the diagram. Write in the user's language, and keep the document's own name for each thing. Explain a technical term in a few words the first time. Leave out a section that has nothing to say, except **Unclear spots** and **Not read**.

- **In short** — two or three sentences: who needs this, what changes for them, and why now.
- **Task** — the goal, what is in scope, what is out of scope, and each acceptance criterion in one plain line.
- **Before and after** — what happens today and what will happen. Write `not stated` when the documents do not describe today.
- **How it works** — the main flow as numbered steps: who acts, which service responds, what is stored or sent. Then one line for each error or alternate path the design describes. Add a small Mermaid sequence diagram only when three or more services take part and the output can render it.
- **What it touches** — services, endpoints, tables, events, roles, feature flags, and other teams. Mark each one new, changed, or reused.
- **Design decisions** — each choice the design makes, the reason it gives, and what it gives up.
- **Task against design** — only the mismatches from step 3. When there are none, say that every criterion has a matching design part.
- **Unclear spots** — up to five places, one line each: where it is and what is missing or conflicting. Do not write them as questions, rank them, or suggest answers. When there are none, say so.
- **Not read** — each document or link you could not open, or `none`.
