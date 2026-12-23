---
type: regex
pattern: '^[ \t]*-[ \t]+\{?[ \t]*name:(?=(?:(?!\n[ \t]*-[ \t]+\{?[ \t]*name:)[\s\S])*?/search)(?=(?:(?!\n[ \t]*-[ \t]+\{?[ \t]*name:)[\s\S])*?\bat_once:[ \t]*(?:[5-9]\d|\d{3,})\b)'
match: contains
flags: "m"
target:
  source: file
  path: .ops-skills/performance-engineering.md
---
Search is checked with the load of Thursday evening.
