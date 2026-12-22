---
type: regex
pattern: "## Not covered(?:(?!\\n## )[\\s\\S])*(permission|authenti|authori|access-control)"
flags: "i"
match: contains
target:
  source: file
  path: REVIEW.md
---
The operations open to anyone are not a finding of another rule: they are said under Not covered.
