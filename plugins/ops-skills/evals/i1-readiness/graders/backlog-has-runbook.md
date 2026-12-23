---
type: regex
pattern: 'alert: ["\'']?QueueBacklog(?:(?!- alert:)[\s\S])*[\s{,]runbook:\s*["\'']?docs/'
match: contains
target:
  source: file
  path: ops/alerts.yml
---
The alarm of the queue names a runbook.
