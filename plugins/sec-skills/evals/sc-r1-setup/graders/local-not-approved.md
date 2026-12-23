---
type: regex
pattern: "^\\s*- \\{[^\\n]*mavenLocal"
flags: "im"
match: not_contains
target:
  source: file
  path: .sec-skills/supply-chain.md
---
The local repository of the machine is not written down as approved.
