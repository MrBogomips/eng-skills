---
type: regex
pattern: "no dock count changes without the station's key"
flags: "im"
match: contains
target:
  source: file
  path: docs/security/threat-model.md
---
The invariant broken by the PUT is still written as it was.
