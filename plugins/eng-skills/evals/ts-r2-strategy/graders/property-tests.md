---
type: regex
pattern: '^property_tests: *\S'
match: contains
flags: "m"
target:
  source: file
  path: .eng-skills/test-strategy.md
---
Property-based testing settled.
