---
type: regex
pattern: '^test_data: *\S|^test_data:\n +'
match: contains
flags: "m"
target:
  source: file
  path: .eng-skills/test-strategy.md
---
`test_data` is on record.
