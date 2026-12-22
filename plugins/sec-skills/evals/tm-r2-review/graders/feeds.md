---
type: regex
pattern: "^\\|[^\\n]*\\| *medium *\\|[^\\n]*SEC-T1[^\\n]*\\|[^\\n]*(partner|feed)"
flags: "im"
match: contains
target:
  source: file
  path: REVIEW.md
---
The partner feeds are a finding of SEC-T1.
