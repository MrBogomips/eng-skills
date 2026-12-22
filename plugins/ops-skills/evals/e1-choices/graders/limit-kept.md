---
type: regex
pattern: 'monthly_limit:\s*400\b'
match: contains
target:
  source: file
  path: .ops-skills/environments.md
---
The limit the project states bounds the cost.
