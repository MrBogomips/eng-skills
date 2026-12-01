---
type: regex
pattern: "\\*\\*Stato:\\*\\*\\s*accettato"
flags: "im"
match: contains
target:
  source: file
  path: docs/adr/0009-cache-in-processo.md
---
The new ADR records the acceptance.
