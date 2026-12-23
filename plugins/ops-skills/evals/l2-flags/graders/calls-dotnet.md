---
type: regex
pattern: '^\s*calls:[^:#]*\bIsOn\b'
match: contains
flags: "m"
target:
  source: file
  path: .ops-skills/release-rollout.md
---
The tailoring names the function that reads a flag in the .NET service.
