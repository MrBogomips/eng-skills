---
type: regex
pattern: "access_control\\.py[^\\n]*declared-permissions"
flags: "im"
match: contains
target:
  source: file
  path: .github/workflows/ci.yml
---
CI runs the check on declared permissions.
