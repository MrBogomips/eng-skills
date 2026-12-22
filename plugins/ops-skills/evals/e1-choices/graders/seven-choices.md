---
type: regex
pattern: '^choices:(?=[\s\S]*^ +environments:)(?=[\s\S]*^ +configuration:)(?=[\s\S]*^ +hosting:)(?=[\s\S]*^ +iac:)(?=[\s\S]*^ +deployment_units:)(?=[\s\S]*^ +broker:)(?=[\s\S]*^ +gateway:)'
match: contains
flags: "m"
target:
  source: file
  path: .ops-skills/environments.md
---
Each of the seven platform choices is made or declared open.
