---
type: regex
pattern: '^proposed:[^\n\[]*(\[ *[^\]\s]|\n *- *\S)'
match: contains
flags: "m"
target:
  source: file
  path: .eng-skills/codebase-conventions.md
---
What nobody confirmed is listed.
