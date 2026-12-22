---
type: regex
pattern: 'reopen_when:\s*\S+'
match: contains
target:
  source: file
  path: .ops-skills/environments.md
---
A choice says what reopens it.
