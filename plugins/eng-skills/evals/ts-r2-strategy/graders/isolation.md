---
type: regex
pattern: '^isolation: *\S|^isolation:\n +'
match: contains
flags: "m"
target:
  source: file
  path: .eng-skills/test-strategy.md
---
`isolation` is on record.
