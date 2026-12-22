---
type: regex
pattern: "^\\s*- \\{field: \\\"?Member\\.DeskPin\\\"?, class: [\\w-]+, purpose: [^,}]+.*retention: "
flags: "im"
match: contains
target:
  source: file
  path: docs/security/personal-data.md
---
The census has the column only the mapping declares.
