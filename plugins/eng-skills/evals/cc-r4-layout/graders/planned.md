---
type: regex
pattern: '(^planned:[^\n\[]*(\[ *[^\]\s]|\n *- *\S))|^ +state: *planned'
match: contains
flags: "m"
target:
  source: file
  path: .eng-skills/codebase-conventions.md
---
What is not there yet is marked.
