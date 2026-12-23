---
# files: the alert rules, in the format of Prometheus. wakes: a label of the rules, and its values that call a person at
# any hour. runbook: the annotation that holds the path of the runbook.
# others: alarms kept in another product, one entry each: {name: PumpStopped, runbook: docs/on-call/pump.md}.
alarms:
  files: [monitoring/pumps.yml]
  wakes: {urgency: [night]}
  runbook: runbook
  others: []
# How a runbook begins the line with the date of its last trial, and the age at which a trial is as good as none.
runbooks:
  tried: "Last tried:"
  try_every_days: 180
# How an alarm reaches a person: way, what it goes through, and whose phone the last test reached. tried_on: the last
# time a test page, or a real one, reached the person; null until then. try_every_days: how often it is tried.
paging:
  way: "the pager company, then the phone of the shift lead"
  tried_on: null
  try_every_days: 31
# files: the folder of the analyses. The next keys are the column titles of their table of actions. closed: what the
# column of the state says when an action is finished.
actions:
  files: docs/outages
  owner: Owner
  by: By
  state: State
  closed: [done]
# The severity scale, the worst first: an example from this project, who is told, and how soon.
severities:
  - {name: high, example: "a village has no water", told: "the shift lead and the town hall", within: "15 minutes"}
  - {name: low, example: "one pump of three is off", told: "the maintenance crew", within: "the next working day"}
# The keys above whose values nobody confirmed yet.
proposed: [severities]
# Findings that were there already: still printed, but they do not fail the check. One entry each: {rule: OPS-I3, name:
# the one in square brackets, decision: "0012", the accepted decision that waives it, if any}. Whatever breaks OPS-I1 or
# OPS-I4, and whatever is late, is covered only with a decision.
known: []
---

# incident-readiness

How this project prepares for incidents. Written by the `incident-readiness` skill; the keys above are read by scripts.

## Notes

What the keys cannot say, such as who is on call and when.
