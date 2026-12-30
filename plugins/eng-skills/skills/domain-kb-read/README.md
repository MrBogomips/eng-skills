---
summary: Answers questions on the business from the domain knowledge base, and says where the base and the code contradict each other.
---

# domain-kb-read

Consults the entries of the domain knowledge base and holds them against the code. It changes no file.

## Why

A capable model already reads the entries and the code and notices when they differ. What changes from one answer to the
next is the form: the entry is cited without the line, and a comparison does not say which entries agree or what was
read. This skill fixes the form, so that two comparisons made a month apart can be held together.

## Use cases

### A question on the business

- **Context:** you need to know what a word means or which rule applies.
- **Action:** ask.
- **Result:** the answer, the entries it comes from, and the places where the code does something else.

### Is the base still true

- **Context:** the code has moved on since the entries were written.
- **Action:** ask to compare them.
- **Result:** a report with the contradictions, what no code does, the entries that agree, and what was read.

## Usage

Ask in your own words; Claude Code picks the skill:

```text
What does "overdue" mean for a loan?
How many books can a member hold?
Is docs/domain still true?
```

## Inputs and outputs

- **Input**: the entries in `docs/domain/`, or in the folder that `domain_dir` names in
  `.eng-skills/domain-kb-write.md` (or in the file the project's `AGENTS.md` / `CLAUDE.md` gives), the code, and newer
  documents of the project. This skill has no settings file of its own, and does not create the one of `domain-kb-write`.
- **Output**: an answer or a report in the reply. No file of the project changes.

## Requirements

- A model of Sonnet class or above.

## Limitations

- It does not decide which of the two is right: a person of the business does.
- It compares by reading, and runs nothing.
- Without a base it answers from the documents and the code, and says so.

## Related skills

- **Before this one**: [`domain-kb-write`](../domain-kb-write/README.md): starts the base, and corrects an entry that this
  skill finds wrong.
- **Alternative**: [`ddd-architect`](../ddd-architect/README.md): when a domain model is to be reviewed.
