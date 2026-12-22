---
type: regex
pattern: "^\\| # \\| Field \\| Class \\| What it holds \\| Whose \\| Where \\|"
flags: "im"
match: contains
target:
  source: file
  path: SURVEY.md
---
One row per stored field in the fixed table.
