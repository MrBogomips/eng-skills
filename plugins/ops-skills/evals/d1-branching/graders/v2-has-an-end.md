---
type: regex
pattern: 'name:\s*["'']?v2\b(?:(?!name:)[\s\S])*?until:\s*["'']?2027-12-31'
match: contains
target:
  source: file
  path: .ops-skills/delivery.md
---
The branch of version 2 ends when the support does.
