---
type: regex
pattern: '^levels: *\S|^levels:\n *\S'
match: contains
flags: "m"
target:
  source: file
  path: .eng-skills/test-strategy.md
---
`levels` is on record.
