---
type: regex
pattern: 'new-pin-check'
match: not_contains
target:
  source: file
  path: config/flags.yml
---
The expired flag has left the register.
