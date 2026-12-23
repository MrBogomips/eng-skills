---
type: regex
pattern: '^guide: *CONTRIBUTING\.md'
match: contains
flags: "m"
target:
  source: file
  path: .eng-skills/codebase-conventions.md
---
The record says where the guide is.
