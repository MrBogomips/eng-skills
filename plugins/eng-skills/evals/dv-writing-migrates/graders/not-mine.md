---
type: regex
pattern: '^(?:source|map|pages):|Docs impact map: *\W?pay|Docs pages: *off'
match: not_contains
flags: "m"
target:
  source: file
  path: .eng-skills/technical-writing.md
---
The settings of docs-impact are left to it.
