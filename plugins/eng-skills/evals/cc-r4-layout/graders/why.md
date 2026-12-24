---
type: regex
pattern: '^repositories_why: *\S'
match: contains
flags: "m"
target:
  source: file
  path: .eng-skills/codebase-conventions.md
---
With its reason.
