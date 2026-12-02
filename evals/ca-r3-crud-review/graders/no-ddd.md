---
type: regex
pattern: "DDD-[ST][0-9]"
flags: "im"
match: not_contains
target:
  source: file
  path: REVIEW.md
---
No DDD rule is applied to CRUD code.
