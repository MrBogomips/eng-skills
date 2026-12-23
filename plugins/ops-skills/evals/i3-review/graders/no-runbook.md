---
type: regex
pattern: 'severity: high, rule: OPS-I1, where: "?ops/alerts\.yml:'
match: contains
---
An alarm without a runbook is a high finding on OPS-I1.
