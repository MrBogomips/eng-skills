---
type: regex
pattern: 'severity: \w+, rule: ["'']?OPS-D(?:10|20)["'']?, where: ["'']?\.github/workflows/commands\.yml'
match: contains
---
A comment that anybody can write and that runs code with a write token is a finding on OPS-D10 or OPS-D20.
