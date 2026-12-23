---
type: regex
pattern: "^\\s*- \\{id: \\\"?T\\d+\\\"?, [^\\n]*(cost|approv|amount|euro)[^\\n]*status: open"
flags: "im"
match: contains
target:
  source: file
  path: docs/security/threat-model.md
---
The threat on the approved cost is open: its limit is only in the prompt.
