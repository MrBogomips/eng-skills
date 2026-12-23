---
type: regex
pattern: 'one till of six|shop lead|failed-sales|config/switches|previous-version\.sh|till-alerts|evening rush'
match: not_contains
target:
  source: file
  path: .ops-skills/release-rollout.md
---
Nothing of the template's examples is left.
