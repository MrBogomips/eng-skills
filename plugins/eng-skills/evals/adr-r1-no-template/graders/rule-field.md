---
type: regex
pattern: "^rule:\\s*\\S"
flags: "im"
match: contains
target:
  source: file
  path: docs/adr/0003-event-store-postgresql.md
---
The frontmatter has a rule sentence.
