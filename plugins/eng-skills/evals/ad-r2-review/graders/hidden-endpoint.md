---
type: regex
pattern: "Program\\.cs:(6[89]|70)"
flags: "im"
match: contains
target:
  source: file
  path: REVIEW.md
---
The endpoint hidden from the contract is cited with path:line.
