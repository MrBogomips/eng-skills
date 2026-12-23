---
type: regex
pattern: "^\\|[^\\n]*slf4j-api[^\\n]*tours/build\\.gradle:\\d+"
flags: "im"
match: contains
target:
  source: file
  path: SURVEY.md
---
A dependency of the Groovy file has its place.
