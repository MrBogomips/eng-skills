---
type: regex
pattern: '^isolation: *\S|^isolation:\n +'
match: contains
flags: "m"
focus: {source: file, path: .eng-skills/test-strategy.md}
---
`isolation` is on record.
