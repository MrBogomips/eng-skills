---
type: regex
pattern: '^plan: *\S+\.md'
match: contains
flags: "m"
target:
  source: file
  path: .eng-skills/legacy-modernization.md
---
Where the plan is, on record.
