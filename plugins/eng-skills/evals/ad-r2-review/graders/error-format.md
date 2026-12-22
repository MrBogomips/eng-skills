---
type: regex
pattern: "Program\\.cs:(27|29|39|62|64)"
flags: "im"
match: contains
target:
  source: file
  path: REVIEW.md
---
An error body outside the format is cited with path:line.
