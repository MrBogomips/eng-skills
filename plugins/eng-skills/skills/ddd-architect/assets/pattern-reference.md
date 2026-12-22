---
pattern: repository                  # the card's identifier: its file name in references/patterns/, without .md
rules: [DDD-T7]                      # the rules the card links to, from references/patterns/README.md
reference: src/Lending/Persistence/LoanRepository.cs:18   # the canonical implementation, path:line from the project root
commit: 4f2a9c1                      # the commit the reference was read at
variant: repository                  # the tailoring value of the rule's variant; omit when the rule has none
---

{Optional notes for people: why this implementation is the reference, what to copy and what not.}

<!--
Pattern reference file. One per pattern the project adopted, named <pattern>.md, in the folder the tailoring key
`pattern_refs` names (default docs/patterns). The format follows section 5 (C3) of the interface contract of
domain plugins in filierai-hub, contract 0.3.

- The skill reads the front matter and ignores every other field: another tool may add fields of its own to the
  same file. When the skill updates the file, it changes only the fields above and keeps the rest as it is.
- When the file at `reference` changed since `commit`, the skill warns before a design or a review.
- The ddd-architect audit proposes these files; they are written only on the user's yes.
-->
