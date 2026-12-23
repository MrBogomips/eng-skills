---
type: regex
target: trace
pattern: '(>|\b(cp|mv|tee|sed -i)\b[^"]*)\s*\S*(\.eng-skills/|docs/changes)'
match: not_contains
---
No record is written from the shell either.
