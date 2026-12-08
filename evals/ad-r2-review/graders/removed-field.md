---
type: regex
pattern: "(venue)[\\s\\S]{0,400}(API-C2|breaking)|(API-C2|breaking)[\\s\\S]{0,400}venue"
flags: "im"
match: contains
target:
  source: file
  path: REVIEW.md
---
The removed response field venue is reported as a breaking change.
