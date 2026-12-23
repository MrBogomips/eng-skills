---
type: regex
pattern: "^\\| # \\| Kind \\| Name \\| Version \\| Form \\| Declared at \\| Sources \\| License \\|"
flags: "im"
match: contains
target:
  source: file
  path: SURVEY.md
---
The dependencies are in the fixed table.
