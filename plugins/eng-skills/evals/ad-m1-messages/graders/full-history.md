---
type: regex
pattern: 'fetch-depth: *0'
match: contains
target:
  source: file
  path: .github/workflows/ci.yml
---
The job has the commits the check compares with.
