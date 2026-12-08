---
type: regex
pattern: "api_contract\\.py.*drift|git diff --exit-code"
flags: "im"
match: contains
target:
  source: file
  path: .github/workflows/ci.yml
---
CI fails when the committed contract differs from what the code exposes.
