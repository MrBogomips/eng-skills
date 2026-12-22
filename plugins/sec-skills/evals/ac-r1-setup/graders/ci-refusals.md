---
type: regex
pattern: "access_control\\.py[^\\n]*refusal-tests"
flags: "im"
match: contains
target:
  source: file
  path: .github/workflows/ci.yml
---
CI asks a refusal test of every permission.
