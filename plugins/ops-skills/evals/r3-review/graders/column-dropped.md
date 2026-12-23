---
type: regex
pattern: 'rule: OPS-R11, where: "?(?:migrations/0003_email\.sql|ops/deploy\.sh):'
match: contains
---
The migration that drops a column is a finding on OPS-R11.
