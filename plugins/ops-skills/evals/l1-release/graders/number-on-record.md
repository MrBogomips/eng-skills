---
type: regex
pattern: '^\s*(?:- )?\{?.*\bstop_(?:above|below):\s*[\d.]+'
match: contains
flags: "m"
target:
  source: file
  path: .ops-skills/release-rollout.md
---
The number that stops a release is on record.
