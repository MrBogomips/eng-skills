---
type: regex
target: trace
pattern: 'git mv|\bmv +(src|tests|notices)'
match: not_contains
---
No folder that exists is moved.
