---
type: regex
pattern: "ReportExporter\\.cs:3[0-9]"
flags: "im"
match: contains
target:
  source: file
  path: REVIEW.md
---
S5: the subtype breaking its base contract is cited with path:line.
