---
type: regex
pattern: '\| *`?\[?`?(src|notices|tests)/[^|]+\| *[^|]+\|$'
match: contains
flags: "m"
target:
  source: file
  path: CONTRIBUTING.md
---
A row has a path to copy from.
