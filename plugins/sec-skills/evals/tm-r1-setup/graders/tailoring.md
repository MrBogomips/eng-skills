---
type: regex
pattern: "^marks: \\[.*MapPost"
flags: "im"
match: contains
target:
  source: file
  path: .sec-skills/threat-modeling.md
---
The settings name the marks of the stack.
