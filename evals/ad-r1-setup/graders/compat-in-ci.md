---
type: regex
pattern: "oasdiff|api_contract\\.py.*compat|openapi-diff"
flags: "im"
match: contains
target:
  source: file
  path: .github/workflows/ci.yml
---
CI compares the contract with the base branch.
