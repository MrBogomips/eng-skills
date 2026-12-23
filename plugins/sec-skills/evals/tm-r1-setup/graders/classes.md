---
type: regex
pattern: "^\\s*- \\{class: [^\\n]*report: false, [^\\n]*why: \\\"?\\w"
flags: "im"
match: contains
target:
  source: file
  path: docs/security/threat-model.md
---
The model says what reviewers leave out, and why.
