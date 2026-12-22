---
type: regex
pattern: "^\\s*- \\{id: \\\"?T\\d+\\\"?, [^\\n]*status: controlled, invariants: \\[\\\"?I\\d+"
flags: "im"
match: contains
target:
  source: file
  path: docs/security/threat-model.md
---
The forged webhook is controlled by an invariant.
