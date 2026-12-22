---
type: regex
pattern: "^\\| # \\| Operation \\| Where \\| Who may call \\| Roles \\|"
flags: "im"
match: contains
target:
  source: file
  path: SURVEY.md
---
One row per operation in the fixed table.
