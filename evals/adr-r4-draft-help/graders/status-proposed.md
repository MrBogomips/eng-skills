---
type: regex
pattern: "\\*\\*Stato:\\*\\*\\s*proposto"
flags: "im"
match: contains
target:
  source: file
  path: docs/adr/0009-autenticazione-partner.md
---
A draft is not accepted.
