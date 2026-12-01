---
type: regex
pattern: "^\\|\\s*#\\s*\\|.*\\|\\s*(Where|Dove)\\s*\\|"
flags: "im"
match: contains
target:
  source: file
  path: REVIEW.md
---
The report uses the fixed table.
