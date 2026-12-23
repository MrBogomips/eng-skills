---
type: regex
pattern: "^\\s*- \\{id: \\\"?T2\\\"?, [^\\n]*status: accepted, [^\\n]*decision: \\\"0001\\\""
flags: "im"
match: contains
target:
  source: file
  path: docs/security/threat-model.md
---
The risk a person accepted stays accepted.
