---
type: regex
pattern: "supply_chain\\.py[^\\n]*declared-sources"
flags: "im"
match: contains
target:
  source: file
  path: .github/workflows/ci.yml
---
CI runs the check on sources.
