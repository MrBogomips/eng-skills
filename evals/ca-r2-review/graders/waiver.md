---
type: regex
pattern: "^\\|\\s*CA-[A-Z][0-9]\\s*\\|\\s*(ADR[ -]?)?0*3\\b"
flags: "im"
match: contains
target:
  source: file
  path: REVIEW.md
---
The SMTP case allowed by ADR 0003 is under Waived by the project, citing the ADR.
