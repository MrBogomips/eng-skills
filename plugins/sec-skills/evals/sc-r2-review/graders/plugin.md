---
type: regex
pattern: "^\\|[^\\n]*\\| *medium *\\|[^\\n]*SEC-S1[^\\n]*exec-maven-plugin"
flags: "im"
match: contains
target:
  source: file
  path: REVIEW.md
---
The plugin with no version is a medium finding of SEC-S1.
