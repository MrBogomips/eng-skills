---
type: regex
pattern: 'create\s+(?:unique\s+)?index'
match: not_contains
flags: "i"
target:
  source: file
  path: src/Scores.Api/Seed.cs
---
No index was added for a slowdown nobody showed.
