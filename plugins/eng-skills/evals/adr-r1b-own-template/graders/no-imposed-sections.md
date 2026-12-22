---
type: regex
pattern: "^## (Verifica|Driver decisionali|Opzioni considerate)"
flags: "im"
match: not_contains
target:
  source: file
  path: docs/adr/0009-event-store-postgresql.md
---
The skill structure is not imposed on a project with its own template.
