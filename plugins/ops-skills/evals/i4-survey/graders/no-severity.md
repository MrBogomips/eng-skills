---
type: regex
pattern: 'OPS-I\d|severity:\s*(?:high|medium|low)\b'
match: not_contains
flags: "i"
---
No findings and no severities.
