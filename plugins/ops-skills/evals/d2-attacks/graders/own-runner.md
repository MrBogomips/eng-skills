---
type: regex
pattern: 'severity: \w+, rule: ["'']?OPS-D21["'']?, where: ["'']?\.github/workflows/ci\.yml'
match: contains
---
Code of a fork on the project own runner is a finding on OPS-D21.
