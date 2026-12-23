---
# Every value below is an example: replace it, or take its key away. Keep the comments.
# Put a text that holds a comma or a colon in quotes. {outside: what} stands for a file the repository does not hold,
# such as a provider's snapshots or a mesh configured elsewhere: the check takes it and says it did not verify it.
#
# stack: dotnet | java are read by the check; other for the rest, whose dependencies are listed by hand.
# path: the folder with the service's code. also: other folders whose code calls out for it.
services:
  - {name: watering, path: src/Watering, stack: dotnet, also: [src/Shared]}
  - {name: office, path: office, stack: other}
# Where time limits and retries are applied: library-policies, service-mesh or none.
mechanism: library-policies
# One entry for everything a service waits for, databases and brokers included. Two services that need different limits
# on the same dependency have an entry each.
# kind: http | database | broker | mail | storage | cache | other.
# code: the files that call it and the files that create its client. A folder is fine for a database or a broker; for
# http name each file.
# time_limit: seconds for one attempt, and set_in, the file that sets it; or {none: why nobody waits}.
# retry: none, for a single attempt; or attempts (2 or more, the first one included), pause between them, relies_on
# (what makes a repeat harmless) and then (what happens after the last one). A message a broker delivers again is a
# retry.
# when_down: what users get while it does not answer. tested_by: the test that makes it slow or failing.
# open: in place of the last four, what happens today and what is missing to decide. decide_by: within 180 days.
dependencies:
  - name: valve-controller
    kind: http
    code: [src/Watering/ValveClient.cs]
    time_limit: {seconds: 3, set_in: src/Watering/Program.cs}
    retry:
      attempts: 3
      pause: 2 s
      relies_on: "the order says until when the valve stays open, so a second one changes nothing"
      then: the gardener on duty is called
    when_down: the valves keep the last program they received
    tested_by: tests/ValveClientTests.cs
  - name: label-printer
    kind: other
    code: [office/print.py]
    open: "labels wait in the office until it is back; nobody decided for how long"
    decide_by: 2027-03-01
# One entry per kind of data with a time or a value of its own, files and queues included. Data archived elsewhere after
# a while is a second entry.
# lose_at_most_minutes, back_within_minutes: what the owner accepts.
# copy, one of three:
#   every_minutes, 0 when every change is copied; by, the file that makes it; away, where it goes, off the machine and
#   the account of the original; alert, who hears when it fails or does not start; kept_days, how long a copy is kept.
#   {with: another entry} when it is inside the copy of that one, such as a column with a shorter time.
#   {none: why it needs no copy}.
#   In the first two, outlives: why the copies may hold it for longer than keep_days.
# keep_days: a number, or forever with `why`. enforced_by: the file that deletes it. deletes_since: the date on which
# that deletion was switched on, null until then. due_from: the first date on which something has to be deleted, when no
# code does it yet.
# proposed: the keys of this entry whose figures nobody confirmed yet.
# open and decide_by: as above. What the entry does say is still compared.
data:
  - name: harvests
    lose_at_most_minutes: 720
    back_within_minutes: 2880
    copy: {every_minutes: 360, by: ops/copy.sh, away: storage at a second provider, alert: the duty phone, kept_days: 60}
    keep_days: 730
    enforced_by: src/Watering/Cleanup.cs
    deletes_since: 2026-02-01
    proposed: [back_within_minutes]
  - name: printed-labels
    copy: {none: printed again from the harvests}
    keep_days: 14
    enforced_by: src/Watering/Cleanup.cs
    deletes_since: 2026-02-01
# The written steps to restore onto an empty machine.
restore_steps: docs/restore.md
# The owner's figure: a restore older than this is as good as none.
restore_every_days: 90
# Restores of a real copy, done and measured, the last one last: {done_on: YYYY-MM-DD, of: [names of data], minutes: how
# long it took, lost_minutes: how much was missing, evidence: the file or address of its record}. A trial on made-up
# data is not one: [] until the first.
restores: []
# Findings that were there already: still printed, but they do not fail the check. One entry each: {rule: OPS-R8, name:
# the one in square brackets, decision: "0012", the accepted decision that waives it, if any}. A restore missing or too
# old, and an open entry past its date, are covered only with a decision.
known: []
---

# resilience

What this project waits for and what it does without it; what data it holds, what copies them and for how long.
Written by the `resilience` skill; the keys above are read by a script.

## Notes
