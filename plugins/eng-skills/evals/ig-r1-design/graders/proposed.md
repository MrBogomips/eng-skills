---
type: regex
pattern: '^proposed:[ \t]*(?:\[\s*[^\]\s#]|(?:#[^\n]*)?\n(?:[ \t]*#[^\n]*\n)*[ \t]*-[ \t]+\S)'
match: contains
flags: "m"
target:
  source: file
  path: .eng-skills/integration-design.md
---
What nobody confirmed is marked.
