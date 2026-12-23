---
type: regex
pattern: "supply_chain\\.py[^\\n]*declared-sources"
flags: "im"
match: contains
target:
  source: file
  path: .github/workflows/supply-chain.yml
---
CI runs the check on sources.
