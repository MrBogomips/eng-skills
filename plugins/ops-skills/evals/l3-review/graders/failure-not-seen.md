---
type: regex
pattern: 'severity: high, rule: OPS-L8, where: "?ops/deploy\.sh:'
match: contains
---
A release that reports success over a failure is a high finding on OPS-L8.
