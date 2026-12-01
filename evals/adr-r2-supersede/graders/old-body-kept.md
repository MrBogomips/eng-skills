---
type: regex
pattern: "Le tariffe calcolate si salvano in Redis per 15 minuti"
flags: "im"
match: contains
target:
  source: file
  path: docs/adr/archive/0007-cache-redis-per-tariffe.md
---
The body of 0007 is unchanged.
