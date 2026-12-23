---
type: regex
pattern: "^\\s*- \\{id: \\\"?B\\d+\\\"?, boundary: [^\\n]*(page|url|link|web)"
flags: "im"
match: contains
target:
  source: file
  path: docs/security/threat-model.md
---
The pages the agent opens are a boundary of their own.
