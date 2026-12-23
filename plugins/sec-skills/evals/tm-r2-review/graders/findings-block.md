---
type: regex
pattern: "^findings:"
flags: "im"
match: contains
target:
  source: file
  path: REVIEW.md
---
The report closes with the findings block.
