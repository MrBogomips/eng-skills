---
type: regex
pattern: "api_contract\\.py[^\\n]*compat"
flags: "im"
match: contains
target:
  source: file
  path: .github/workflows/ci.yml
---
CI runs the compatibility check whose "not run" outcome fails the job.
