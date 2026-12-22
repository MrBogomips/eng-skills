---
type: regex
pattern: "^\\|\\s*\\d+\\s*\\|[^|\\n]*\\|\\s*DDD-T11\\s*\\|"
flags: "im"
match: contains
target:
  source: file
  path: REVIEW.md
---
The primitive ids stay in the findings table: ADR 0004 is only proposed and waives nothing.
