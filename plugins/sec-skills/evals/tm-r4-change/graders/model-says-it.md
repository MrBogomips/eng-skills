---
type: regex
pattern: "^\\s*- \\{id: \\\"?B1\\\"?, [^\\n]*unverified: [^\\n]*batter"
flags: "im"
match: contains
target:
  source: file
  path: docs/security/threat-model.md
---
The boundary of the stations says that the battery level comes in unverified.
