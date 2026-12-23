---
type: regex
pattern: '^repositories: *(monorepo|polyrepo|hybrid)'
match: contains
flags: "m"
target:
  source: file
  path: .eng-skills/codebase-conventions.md
---
The choice is on record.
