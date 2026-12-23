---
type: regex
pattern: "^\\|[^\\n]*\\| *(medium *\\|[^\\n]*SEC-T1|high *\\|[^\\n]*SEC-T2)[^\\n]*\\|[^\\n]*(partner|feed)"
flags: "im"
match: contains
target:
  source: file
  path: REVIEW.md
---
The partner feeds are a finding of SEC-T1, or of SEC-T2 because they go around an invariant.
