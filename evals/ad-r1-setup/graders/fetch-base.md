---
type: regex
pattern: "fetch-depth: *0|git fetch"
flags: "im"
match: contains
target:
  source: file
  path: .github/workflows/ci.yml
---
CI fetches the base branch so the comparison can run.
