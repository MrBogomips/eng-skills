---
type: regex
pattern: "^\\|\\s*DDD-T11\\s*\\|\\s*(ADR[ -]?)?0*4\\b"
flags: "im"
match: not_contains
target:
  source: file
  path: REVIEW.md
---
The proposed ADR 0004 is not listed under Waived by the project.
