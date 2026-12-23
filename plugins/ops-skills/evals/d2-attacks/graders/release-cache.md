---
type: regex
pattern: 'severity: \w+, rule: ["'']?OPS-D23["'']?, where: ["'']?\.github/workflows/release\.yml'
match: contains
---
The release that restores a cache by a loose prefix is a finding on OPS-D23.
