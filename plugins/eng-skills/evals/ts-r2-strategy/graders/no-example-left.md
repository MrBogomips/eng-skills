---
type: regex
pattern: '^[^#\n]*(Seeds|label printer|mysql)'
match: not_contains
flags: "m"
target:
  source: file
  path: .eng-skills/test-strategy.md
---
No example of the template left in the file.
