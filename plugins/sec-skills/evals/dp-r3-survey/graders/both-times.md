---
type: regex
pattern: "^\\|[^\\n]*24[^\\n]*\\|[^\\n]*36[^\\n]*\\|"
flags: "im"
match: contains
target:
  source: file
  path: SURVEY.md
---
The promised time and the one in the code are both there.
