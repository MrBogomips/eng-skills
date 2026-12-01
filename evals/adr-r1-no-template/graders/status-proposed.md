---
type: regex
pattern: "^status:\\s*\"?propost"
flags: "im"
match: contains
target:
  source: file
  path: docs/adr/0003-event-store-postgresql.md
---
The ADR is proposed: nobody said who accepted it.
