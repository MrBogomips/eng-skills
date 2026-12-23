---
# Every value below is an example: replace it, or take its key away. Keep the comments.
# Put a text that holds a comma or a colon in quotes. {outside: what} stands for a file the repository does not hold,
# such as a hosted dashboard: the check takes it and says it did not verify it.
#
# How a version reaches its users: direct (everyone at once, with `why`), gradual (server by server, or group by group),
# canary (a small part, compared with the rest before going on) or blue-green (a second set of servers, then a switch).
strategy: canary
# Who gets it, in order, and how long each step holds before the next one.
steps:
  - {to: one till of six, hold: until the next evening rush is over}
  - {to: every till, hold: a week before the old version is deleted}
# The role that stops a release, without asking anyone.
decides: the shop lead on duty
# Each signal that stops a release. measure: what is measured, with its unit, on the new version apart from the old one.
# read_from: the file that holds the query or the alert. usual: its value on a normal day.
# stop_above or stop_below: the number. over_minutes: how long it must last; 0, at once.
stop:
  - name: failed-sales
    measure: "percentage of sales that fail or never answer, tills with the new version"
    read_from: ops/till-alerts.yml
    usual: 0.3
    stop_above: 2
    over_minutes: 10
# by: the script that puts the previous version back. data: why the previous version works on the data the new one
# leaves. tried_on: the last trial of these very steps, on real servers or a true copy of them; null until then.
# tried_with, evidence: where it was tried, and the file or address of its record.
way_back:
  by: ops/previous-version.sh
  data: "a release only adds to the schema; what it stops using goes in a later one"
  tried_on: null
  tried_with: null
  evidence: null
# A trial older than this is as good as none.
try_every_days: 180
# none when the project has no flags. register: the file with the flags, YAML or JSON; the path of this file, when the
# project's own cannot hold an owner and a date, with the flags under a key added here. list: the key that holds them,
# with dots for a key inside another. name, owner, expires, kind: the project's names for those fields. temporary,
# permanent: the values of kind. Without `kind`, every flag has a date, or never. read_in: the folders of the code.
# calls: the functions whose first argument is a flag.
flags:
  register: config/switches.yml
  list: switches
  name: name
  owner: owner
  expires: remove_by
  kind: kind
  temporary: [launch]
  permanent: [operations]
  read_in: [src]
  calls: [IsEnabled]
# The keys above whose values nobody confirmed yet.
proposed: [decides]
# Findings that were there already: still printed, but they do not fail the check. One entry each: {rule: OPS-L6, name:
# the one in square brackets, decision: "0012", the accepted decision that waives it, if any}. An expired flag, and
# whatever breaks OPS-L1 or OPS-L2, are covered only with a decision.
known: []
---

# release-rollout

How a version reaches its users, what stops it and how it is taken back; where the feature flags are declared.
Written by the `release-rollout` skill; the keys above are read by a script.

## Notes
