---
type: regex
pattern: "^\\|[^\\n]*guava[^\\n]*33\\.\\+[^\\n]*libs\\.versions\\.toml:\\d+"
flags: "im"
match: contains
target:
  source: file
  path: SURVEY.md
---
A version of the catalog has its place.
