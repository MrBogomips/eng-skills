---
type: regex
pattern: '^branching:\s*(?:\{\s*)?model:\s*["'']?(?:trunk-based|github-flow)'
match: contains
flags: "m"
target:
  source: file
  path: .ops-skills/delivery.md
---
The model is in the tailoring, and it has one line of development.
