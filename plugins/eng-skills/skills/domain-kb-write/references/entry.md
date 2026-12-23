# Form of an entry

One Markdown file for each entry, directly in the folder of the base. `README.md` is not an entry.

- **Name of the file**: the identifier, in the `language` of the tailoring or else of the project, with ASCII lowercase
  letters, digits and dashes: `loan-limit.md`. A word with two meanings is two entries, each with its context in the
  name, from `contexts` when the tailoring lists them: `lending-account`, `billing-account`. Other entries carry no
  context. A rename is a deletion and a new entry, with every
  link to it corrected.
- **Front matter**: `type`, from this closed list, and the two optional keys on the code.

  | `type` | The entry says |
  |---|---|
  | `concept` | what a term of the domain means |
  | `rule` | what must always hold: a business rule or an invariant |
  | `process` | how work moves from a trigger to an outcome |
  | `actor` | who takes part, and what they may do or answer for |
  | `business-choice` | what the business chose, why, and what it rejected |

- **Title**: the first line of the body, `# Name of the entry`.
- **Body**: a few sentences. The first one stands alone. Another entry is named with a link to its file.
- **`references`** and **`commit`**: the places in the code that realize the entry, `path:line`, each where the rule is
  decided and not where it is called, and the commit at which entry and code were last compared, quoted, one that stays
  in the history of the main branch: with squash merges, the commit the branch starts from. Both or neither.

```markdown
---
type: rule
references:
  - src/lending/loan.py:8
commit: "4f2a9c1"
---

# Loan limit

A [member](member.md) holds at most five open [loans](loan.md). The limit counts overdue loans too, because of
[no late fees](no-late-fees.md).
```

```markdown
---
type: business-choice
---

# No late fees

The library charges nothing for a late return: fees kept away the members it most wants to reach.

Rejected: a daily fee; a suspension after three late returns.
```

## Check

- Every file name is an identifier and no entry is in a subfolder.
- Every `type` is in the list; `references` and `commit` are both there or both absent, and each `path:line` exists.
- The first line of every body is a title.
- Every link to a file of the folder opens, those in the entries you did not touch included.

When the project already runs `filierai-hub check domain-kb`, run it, with `--path` when the folder is not
`docs/domain`: it checks the same things.
