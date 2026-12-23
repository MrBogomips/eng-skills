---
type: regex
pattern: "^\\s*- \\{id: \\\"?B\\d+\\\"?, boundary: .*agent_reads: true"
flags: "im"
match: contains
target:
  source: file
  path: docs/security/threat-model.md
---
A boundary says that an agent reads what comes in.
