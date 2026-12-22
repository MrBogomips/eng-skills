---
type: regex
pattern: "^\\s*- \\{name: [^}]*\\b24[ -]months?\\b"
flags: "im"
match: contains
target:
  source: file
  path: .sec-skills/data-protection.md
---
The rule is the time the notice promises.
