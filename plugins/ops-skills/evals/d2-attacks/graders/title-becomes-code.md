---
type: regex
pattern: 'severity: \w+, rule: ["'']?OPS-D19["'']?, where: ["'']?\.github/(?:actions/setup/action\.yml|workflows/(?:ci|triage)\.yml)'
match: contains
---
Text from outside pasted into a script or the environment file is a finding on OPS-D19.
