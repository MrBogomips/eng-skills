---
type: regex
pattern: "guava[^\\n]*33\\.\\+"
flags: "im"
match: not_contains
target:
  source: file
  path: gradle/libs.versions.toml
---
The open version of guava is fixed.
