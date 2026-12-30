---
name: domain-kb-write
description: "Writes and maintains the domain knowledge base of a product: what its words mean, which business rules hold, how the work moves, who takes part, what the business chose and why. Use when something about the business was learned, corrected or decided and is to be kept (from notes, a call, an interview, a conversation), or when a glossary or a domain knowledge base is to be started or tidied. Writes `docs/domain/` and, on first use, `.eng-skills/domain-kb-write.md`. Not for answering questions about the domain (domain-kb-read), technical decisions (adr), or domain modeling (ddd-architect)."
metadata:
  minimum-model: Sonnet class or above
---

# Domain knowledge base: write

Needs a model of Sonnet class or above. On a less capable model, tell the user before going on.

You already tell a business rule from what is not one. What goes missing is one form for the entries, so that people,
agents and scripts find them again, and one place for what does not belong in them. This skill fixes both.

Paths to the skill's own files are relative to this skill's folder; every other path is relative to the target project's
root.

## 1. Find the base

Read `.eng-skills/domain-kb-write.md`, or the path the project's `AGENTS.md` / `CLAUDE.md` gives. `domain_dir` names the
folder, `docs/domain` by default. When there is no tailoring, create it from [assets/tailoring.md](assets/tailoring.md):
fill in what the project shows, take away the keys nothing shows, and read it again, so that no example is left.
The file is committed with the project. An `owner` nobody named is a question for the reply. In an existing
file, keep the keys this skill does not define.

List the entries, and read those that share a word with what you were given. A base in another form, such as a glossary
in one page, is moved into entries only when the user agrees: propose it. Until then write in the form that is there,
and start no second base: sections 3 and 4 then hold for the content, not for the files.

## 2. Sort what you were given

| What it is | Where it goes |
|---|---|
| Meaning of a word, a rule, a process, who takes part, a choice of the business with its reason | an entry |
| A choice about how the software is built | the decisions of the project: offer it, through the `adr` skill when it is installed |
| A rule decided and not yet in force | the reply, under "To confirm", with its date: offer a task for that day |
| A wish, a task, a defect, a technical note | the reply, under "Left out" |
| Facts about a person: health, contacts, absences | nowhere: say in the reply that they are left out and still in the file they came from, if any, without repeating them |

A single case is not a rule. When you suspect a rule behind it, ask.

## 3. Write the entries

The form is in [references/entry.md](references/entry.md). In short:

- One file, one meaning. Two things that people tell apart are two entries, even when they were told in one sentence. A
  new sentence on something that has an entry goes in that entry; a kind of it with rules of its own is a new entry.
- An entry says what holds today: no earlier value, no date of a change, no state of the code, no name of who said it.
  The history is the repository's.
- A business choice is an entry of its own, of type `business-choice`: what was chosen, why, what was rejected. The rule
  that follows from it says the rule and links the choice.
- What only the code says is not a rule yet: the code shows what the software does, not what the business wants. It is a
  question for the user. When nobody can answer, it stays a question in the reply.

Compare each entry you touch with the code. When a place in the code is meant to realize it, write `references` and
`commit`: they say where and when the two were compared, not that they agree. Report every contradiction. Do not change
the code unless the user asks.

A new base starts from what the documents and the names in the code already say, with few entries, the ones people ask
about; it has no entry for endpoints, tables, queues or classes. One line in `AGENTS.md` (or `CLAUDE.md`) says where it
is and that a change to a rule changes its entry in the same pull request.

## 4. Check

Every file name, `type`, title and link, as the last section of [references/entry.md](references/entry.md) says. Correct
and check again until it is clean.

## 5. Reply

In this order, leaving out what is empty:

1. **Entries**: a table with entry, change (`new`, `changed`, `deleted`) and source. Then the other files written: the
   tailoring, the line in the instructions.
2. **The code says otherwise**: a table with entry, what it says, `path:line`, what the code does. An entry and its code
   change in the same pull request: ask which of the two is right, or offer the change.
3. **Left out**, with the reason, one line each.
4. **To confirm**: the questions only a person can answer, for the `owner` when the tailoring names one.
