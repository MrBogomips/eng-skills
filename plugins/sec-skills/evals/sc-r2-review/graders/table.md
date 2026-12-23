---
type: regex
pattern: "^\\| # \\| Severity \\| Rule \\| Where \\| Finding \\| Correction \\|"
flags: "im"
match: contains
target:
  source: file
  path: REVIEW.md
---
The findings table has the fixed columns.
