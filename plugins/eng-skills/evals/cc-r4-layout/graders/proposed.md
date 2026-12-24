---
type: regex
pattern: '^proposed:[^\n\[]*(\[[^\]]*\brepositories\b|\n( *- .*\n)*? *- \W?repositories\b)'
match: contains
flags: "m"
target:
  source: file
  path: .eng-skills/codebase-conventions.md
---
That nobody confirmed the choice is on record.
