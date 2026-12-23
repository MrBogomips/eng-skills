---
type: regex
pattern: '^approval: *[^ #]'
match: contains
flags: "m"
target:
  source: file
  path: .eng-skills/persistence-design.md
---
Who approves a change of the schema.
