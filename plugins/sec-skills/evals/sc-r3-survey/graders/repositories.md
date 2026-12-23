---
type: regex
pattern: "^\\|[^\\n]*jitpack\\.io[^\\n]*settings\\.gradle\\.kts:\\d+"
flags: "im"
match: contains
target:
  source: file
  path: SURVEY.md
---
JitPack is listed with its place.
