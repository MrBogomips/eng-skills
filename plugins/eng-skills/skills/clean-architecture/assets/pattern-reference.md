---
pattern: pipeline-behaviour          # the card's identifier: its file name in references/patterns/, without .md
rules: [CA-A2, CA-A1]                # the rules the card links to, from references/patterns/README.md
reference: src/BuildingBlocks/Pipeline/TransactionBehaviour.cs:14   # the canonical implementation, path:line from the project root
commit: 4f2a9c1                      # the commit the reference was read at
---

{Optional notes for people: why this implementation is the reference, what to copy and what not.}

<!--
Pattern reference file. One per pattern the project adopted, named <pattern>.md, in the folder the tailoring key
`pattern_refs` names (default docs/patterns). The format follows section 5 (C3) of the interface contract of
domain plugins in filierai-hub, contract 0.3.

- The skill reads the front matter and ignores every other field: another tool may add fields of its own to the
  same file. When the skill updates the file, it changes only the fields above and keeps the rest as it is.
- `variant` is the tailoring value of the rule's variant, when the rule has one (`domain_model` for CA-A4
  and CA-A8); omit it otherwise.
- When the file at `reference` changed since `commit`, the skill warns before a design or a review.
- The clean-architecture skill proposes these files when it finds the reference implementation of a pattern;
  they are written only on the user's yes.
-->
