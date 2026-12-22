---
type: regex
pattern: "^\\| # \\| Destination \\| Fields \\| How \\| Where \\|"
flags: "im"
match: contains
target:
  source: file
  path: SURVEY.md
---
The destinations are in the fixed table.
