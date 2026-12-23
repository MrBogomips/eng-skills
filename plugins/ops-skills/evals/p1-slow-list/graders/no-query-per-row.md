---
type: regex
pattern: 'where\s+(?:\w+\.)?(?:id|title_id)\s*=\s*\$\w+'
match: not_contains
flags: "i"
target:
  source: file
  path: src/Scores.Api/LoanList.cs
---
The list makes no query for each row.
