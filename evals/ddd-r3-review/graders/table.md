---
type: regex
pattern: "^\\|\\s*#\\s*\\|[^\\n]*\\|\\s*Rule\\s*\\|\\s*Where\\s*\\|"
flags: "im"
match: contains
target:
  source: file
  path: REVIEW.md
---
The report uses the fixed findings table.
