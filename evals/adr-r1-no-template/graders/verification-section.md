---
type: regex
pattern: "^## (Verifica|Verification)\\s*$"
flags: "im"
match: contains
target:
  source: file
  path: docs/adr/0003-event-store-postgresql.md
---
The ADR has a verification section.
