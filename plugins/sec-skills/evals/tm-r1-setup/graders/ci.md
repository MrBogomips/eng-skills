---
type: regex
pattern: "threat_modeling\\.py check model-current"
flags: "im"
match: contains
target:
  source: file
  path: .github/workflows/ci.yml
---
CI runs the check.
