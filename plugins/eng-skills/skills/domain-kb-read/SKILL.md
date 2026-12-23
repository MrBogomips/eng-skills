---
name: domain-kb-read
description: "Consults the domain knowledge base of a product, one Markdown file for each entry, usually in `docs/domain/`, and says where it and the code contradict each other. Use when asked what a word of the business means, which business rule applies, how a process works or why the business chose so; or when the knowledge base is to be compared with the code. Changes no file. Not for adding, correcting or starting entries (domain-kb-write), reviewing a domain model (ddd-architect), or questions about how the software is built."
metadata:
  minimum-model: Sonnet class or above
---

# Domain knowledge base: read

Needs a model of Sonnet class or above. On a less capable model, tell the user before going on.

The base says what the business wants, the code what the software does. This skill gives both, in a fixed form, and never
decides which is right. It changes no file.

## 1. Find the base

The folder is `domain_dir` in `.eng-skills/domain-kb-write.md`, or in the file the project's `AGENTS.md` / `CLAUDE.md`
gives for that skill; `docs/domain` when neither names one. A glossary in one page is a base too: cite its lines. When
there is neither, say so in the first line, answer from the documents and the code, and offer to start one with
`domain-kb-write`.

For a question, read the entries it needs and not the whole folder. In every case hold each entry you read against the
code in its `references`, or the place you find when it has none, and against newer documents of the project, such as
the notes of a meeting, without repeating facts about people.

## 2. Answer a question

The answer first, in a few sentences, in the words of the base. When the code or a newer document contradicts it, say so
there, next to the statement. Then, with these titles, leaving out what is empty:

1. **From the base**: each statement you used, with entry and line (`docs/domain/loan-limit.md:9`), and the `path:line`
   of the code that agrees, or "contradicted", "not found in the code" or "not compared".
2. **Contradicted by**: a table with entry and line, what it says, `path:line` of the code or of the newer document, what
   that does or says, with an example in numbers when there are any.
3. **Not in the base**: what you took from elsewhere, with its source, and what nobody has written.

When something is contradicted, close with who has to decide: the `owner` in the tailoring, or a person of the business.
Offer to correct the entry, with `domain-kb-write`, or the code.

## 3. Compare the base with the code

Every entry, or those in the scope you were given, in this report:

```markdown
# Domain knowledge base and code: {system}

{YYYY-MM-DD} · Commit: {short hash} · Base: {folder}, {N} entries · Contradictions: {n}

## Contradictions

| Entry | It says | Where | It does or says |
|---|---|---|---|

## Not found in the code

| Entry | It says | Looked for in |
|---|---|---|

## Agree

| Entry | What agrees | Compared with |
|---|---|---|

## Coverage

Entries read: {n of N} · Code read: {paths} · Not read: {paths and reason}
```

- One row is one statement against one place, with the line of the entry and `path:line` of the code or of a newer
  document. {n} counts the rows of "Contradictions". An entry can be in more than one table.
- "Not found in the code" holds what an entry describes and no code does. It may be done by hand or by another system:
  say that you do not know. A business choice with nothing for the code to do goes under "Agree", with "nothing to
  compare".
- An empty section stays, with "None". Other remarks go after the report, below a horizontal line.
