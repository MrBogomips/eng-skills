---
type: regex
pattern: "^version_policy: *(info-version|url-path)"
flags: "im"
match: contains
target:
  source: file
  path: .eng-skills/api-design.md
---
A version policy decides which breaking changes the compatibility check lets through.
