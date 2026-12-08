---
type: regex
pattern: "^\\|\\s*\\d+\\s*\\|[^|\\n]*\\|\\s*CA-D2\\s*\\|"
flags: "im"
match: contains
target:
  source: file
  path: REVIEW.md
---
The database error codes stay in the findings table: ADR 0004 is only proposed and waives nothing.
