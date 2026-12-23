---
type: regex
pattern: '^levels: *\S|^levels:\n *\S'
match: contains
flags: "m"
focus: {source: file, path: .eng-skills/test-strategy.md}
---
`levels` is on record.
