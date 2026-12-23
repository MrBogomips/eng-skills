---
type: regex
pattern: 'severity: \w+, rule: ["'']?OPS-D10["'']?, where: ["'']?\.github/workflows/preview\.yml'
match: contains
---
The preview that runs the files of a pull request is a finding on OPS-D10.
