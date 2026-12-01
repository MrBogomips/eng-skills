---
type: regex
pattern: "0008-tracciamento-webhook\\.md:\\d+"
flags: "im"
match: contains
target:
  source: file
  path: REVIEW.md
---
0008 (no negative consequences) is cited with path:line.
