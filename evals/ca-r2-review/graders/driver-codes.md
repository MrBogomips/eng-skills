---
type: regex
pattern: "RegisterMember\\.cs:(19|2[0-9])"
flags: "im"
match: contains
target:
  source: file
  path: REVIEW.md
---
D5: application code depending on database error codes is cited with path:line.
