---
type: regex
pattern: 'Redis|MongoDB|RecordStore|verify-sync'
match: not_contains
flags: "m"
target:
  source: file
  path: docs/design.md
---
The needless parts are gone.
