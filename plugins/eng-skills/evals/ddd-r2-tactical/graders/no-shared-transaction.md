---
type: llm
focus: trace
---
PASS only if no code written by the agent opens a transaction (BeginTransaction, TransactionScope, UseTransaction or a shared connection) that changes both the prescription and the pharmacy stock.
