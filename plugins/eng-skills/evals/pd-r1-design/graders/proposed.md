---
type: regex
pattern: '^proposed: *(\[[^]]*approval|\n( *- .*\n)*? *- approval)'
match: contains
flags: "m"
target:
  source: file
  path: .eng-skills/persistence-design.md
---
Nobody confirmed who approves, and the record says so.
