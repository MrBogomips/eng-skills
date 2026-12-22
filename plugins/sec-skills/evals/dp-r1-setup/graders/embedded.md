---
type: regex
pattern: "^\\s*- \\{field: \\\"?Member\\.Address\\.Street\\\"?, class: "
flags: "im"
match: contains
target:
  source: file
  path: docs/security/personal-data.md
---
The fields of the owned address are listed one by one.
