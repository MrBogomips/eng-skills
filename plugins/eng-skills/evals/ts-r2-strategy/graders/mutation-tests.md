---
type: regex
pattern: '^mutation_tests: *\S'
match: contains
flags: "m"
target:
  source: file
  path: .eng-skills/test-strategy.md
---
Mutation testing settled.
