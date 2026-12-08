---
type: regex
pattern: "^\\|\\s*CA-A3\\s*\\|\\s*(ADR[ -]?)?0*5\\b"
flags: "im"
match: not_contains
target:
  source: file
  path: REVIEW.md
---
ADR 0005, accepted but without CA-A3 in realizes, is not listed under Waived by the project.
