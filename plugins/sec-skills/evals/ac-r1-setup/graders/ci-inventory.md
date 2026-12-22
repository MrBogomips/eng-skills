---
type: regex
pattern: "access_control\\.py[^\\n]*inventory-current"
flags: "im"
match: contains
target:
  source: file
  path: .github/workflows/ci.yml
---
CI compares the inventory with the code.
