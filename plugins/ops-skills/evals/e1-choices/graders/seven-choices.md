---
type: regex
pattern: '^(?=[\s\S]*^\s+gateway:)(?=[\s\S]*^\s+deployment_units:)(?=[\s\S]*^\s+broker:)(?=[\s\S]*^\s+iac:)[\s\S]*^\s+hosting:'
match: contains
flags: "m"
target:
  source: file
  path: .ops-skills/environments.md
---
Every platform choice is made or declared open.
