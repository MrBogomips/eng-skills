---
type: regex
pattern: "^\\|\\s*\\d+\\s*\\|[^|\\n]*\\|\\s*CA-A3\\s*\\|"
flags: "im"
match: contains
target:
  source: file
  path: REVIEW.md
---
The command returning a view stays in the findings table: ADR 0005 is accepted but does not list CA-A3 in realizes.
