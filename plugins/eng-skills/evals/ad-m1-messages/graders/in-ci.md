---
type: regex
pattern: '^[^#\n]*api_contract\.py\b.*\bmessages\b'
match: contains
flags: "m"
target:
  source: file
  path: .github/workflows/ci.yml
---
The check on published examples runs in CI.
