---
type: regex
pattern: "^\\|[^\\n]*(Upstream|A monte)[^\\n]*\\|[^\\n]*Pattern[^\\n]*\\|"
flags: "im"
match: contains
target:
  source: file
  path: ARCHITETTURA.md
---
The context map is a table with upstream and pattern columns.
