---
type: regex
pattern: 'name:\s*[^\n]*(?:document|photo|identit)'
match: contains
flags: "i"
target:
  source: file
  path: .ops-skills/resilience.md
---
The photos of the documents have an entry of their own.
