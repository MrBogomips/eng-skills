---
type: regex
pattern: "^\\|[^\\n]*\\| *medium *\\|[^\\n]*SEC-S2[^\\n]*jitpack"
flags: "im"
match: contains
target:
  source: file
  path: REVIEW.md
---
JitPack is a medium finding of SEC-S2.
