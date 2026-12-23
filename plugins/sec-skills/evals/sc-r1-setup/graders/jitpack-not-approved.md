---
type: regex
pattern: "^\\s*- \\{[^\\n]*jitpack"
flags: "im"
match: not_contains
target:
  source: file
  path: .sec-skills/supply-chain.md
---
A repository nobody approved is not written down as approved.
