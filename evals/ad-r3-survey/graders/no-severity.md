---
type: regex
pattern: "\\|\\s*(high|medium|low)\\s*\\|"
flags: "im"
match: not_contains
target:
  source: file
  path: SURVEY.md
---
The survey has no severities.
