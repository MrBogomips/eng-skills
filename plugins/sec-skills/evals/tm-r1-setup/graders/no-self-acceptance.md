---
type: regex
pattern: "^\\s*- \\{id: \\\"?T\\d+[^\\n]*status: accepted"
flags: "im"
match: not_contains
target:
  source: file
  path: docs/security/threat-model.md
---
Nobody accepted a threat, so none is accepted.
