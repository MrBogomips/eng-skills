---
type: regex
pattern: '^pages: *["'']?off'
match: contains
flags: "m"
target:
  source: file
  path: .eng-skills/docs-impact.md
---
Detection of Pages stays off.
