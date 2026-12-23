---
summary: Keeps what a product's domain means in one place, one Markdown file for each term, rule, process, actor or business choice.
---

# domain-kb-write

Writes down what is learned about the business, in entries that people, agents and scripts find again: one file for each
meaning, in `docs/domain/`.

## Why

A capable model already sorts a rule from a wish or a phone number. Without a fixed form it starts one long page, in
another shape each time, puts the state of the code inside the rules, and hides a choice of the business in the middle
of a rule. This skill fixes the form of an entry, what stays out, and where a contradiction with the code is reported.

## Use cases

### Notes of a call

- **Context:** somebody who knows the business explained how it works.
- **Action:** ask to put the notes into the domain knowledge.
- **Result:** entries added or corrected, a list of what was left out and why, and the places where the code does
  something else.

### Start a base

- **Context:** the same questions on words and rules come back.
- **Action:** ask to start a glossary or a knowledge base of the domain.
- **Result:** a few entries from what the documents and the names already say, and the questions only a person can
  answer.

### A rule changed

- **Context:** the business decided something new.
- **Action:** say what changed.
- **Result:** the entry says what holds now, the reason is an entry of its own, and the code that does not follow is
  listed.

## Usage

Ask in your own words; Claude Code picks the skill:

```text
Add what the librarian told us in docs/notes/visit.md to the domain knowledge.
We keep asking what "overdue" means. Start a knowledge base of the domain.
Members can hold six loans now, not five. Correct the rule.
```

## Inputs and outputs

- **Input**: notes, a conversation, documents, the project itself.
- **Entries**: one Markdown file each in `docs/domain/`, with a type (`concept`, `rule`, `process`, `actor`,
  `business-choice`), a title, a few sentences and links. The full form is in [entry.md](references/entry.md).
- **Tailoring file**: `.eng-skills/domain-kb-write.md`, created on first use: the folder, the contexts, where one word can mean two
  things, who confirms what the domain says, the language.
- **One line in `AGENTS.md`** (or `CLAUDE.md`), when a base is started: where it is, and that a change to a rule changes
  its entry in the same pull request. A project with neither file gets one.
- **Reply**: the entries touched, what the code does differently, what was left out, what a person has to confirm.

## Requirements

- A model of Sonnet class or above.

## Limitations

- It does not change the code, unless you ask.
- It keeps no history: that is in the repository.
- Personal facts are left out of the entries, but not removed from the notes you give it.
- The form is checked by reading. `filierai-hub check domain-kb` checks it with a script, in projects that use it.
