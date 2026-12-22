---
type: regex
pattern: "^\\s*- \\{field: \\\"?DeskEvent\\.Payload\\\"?, class: "
flags: "im"
match: contains
target:
  source: file
  path: docs/security/personal-data.md
---
The serialized copy of the member is personal data.
