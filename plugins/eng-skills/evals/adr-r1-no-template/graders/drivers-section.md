---
type: regex
pattern: "^## (Driver decisionali|Decision drivers)\\s*$"
flags: "im"
match: contains
target:
  source: file
  path: docs/adr/0003-event-store-postgresql.md
---
The ADR lists its decision drivers.
