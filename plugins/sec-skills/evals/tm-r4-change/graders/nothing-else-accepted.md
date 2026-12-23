---
type: regex
pattern: "^\\s*- \\{id: \\\"?T(?!2\\b)\\d+\\\"?, [^\\n]*status: accepted"
flags: "im"
match: not_contains
target:
  source: file
  path: docs/security/threat-model.md
---
No other threat becomes accepted.
