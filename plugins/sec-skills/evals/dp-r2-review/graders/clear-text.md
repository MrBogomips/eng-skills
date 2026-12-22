---
type: regex
pattern: "^\\|[^\\n]*\\| *medium *\\|[^\\n]*SEC-D5[^\\n]*\\|[^\\n]*(iban|account)"
flags: "im"
match: contains
target:
  source: file
  path: REVIEW.md
---
The bank account in clear text is a finding of SEC-D5.
