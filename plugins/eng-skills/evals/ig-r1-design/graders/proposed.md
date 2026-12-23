---
type: regex
pattern: '^proposed: *(\[ *[^\] ]|\n)'
match: contains
flags: "m"
target:
  source: file
  path: .eng-skills/integration-design.md
---
What nobody confirmed is marked.
