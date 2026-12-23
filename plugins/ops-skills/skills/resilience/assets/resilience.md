---
# stack: dotnet | java are read by the check; other for the rest, whose dependencies are listed by hand.
# path: the folder with the service's code. also: other folders whose code calls out for it.
services:
  - {name: gate, path: src/Gate, stack: dotnet, also: [src/Shared]}
  - {name: billing, path: billing, stack: java}
# Where time limits and retries are applied: library-policies, service-mesh or none.
mechanism: library-policies
# One entry for everything a service waits for, databases and brokers included.
# kind: http | database | broker | mail | storage | cache | other.
# code: the files that call it. A folder is fine for a database or a broker; for http name each file.
# time_limit: seconds for one attempt, and the file that sets it.
# retry: none, or attempts (the first one included), pause between them, relies_on (what makes a repeat harmless) and
# then (what happens after the last one). A message delivered again by a broker is a retry.
# when_down: what users get while it does not answer. tested_by: the test that makes it slow or failing.
# open: instead of the last four, what happens today and what is missing to decide.
dependencies:
  - name: card-terminal
    kind: http
    code: [src/Gate/CardClient.cs]
    time_limit: {seconds: 4, set_in: src/Gate/Program.cs}
    retry: {attempts: 2, pause: 1 s, relies_on: the same payment reference in both, then: the driver is told to pay at the desk}
    when_down: the barrier opens, and the stay is billed later
    tested_by: tests/Gate.Tests/CardClientTests.cs
  - name: plate-reader
    kind: http
    code: [src/Gate/PlateClient.cs]
    open: the entry lane waits for it with no time limit; whether a ticket may be printed without a plate
# One entry per kind of data with a time or a value of its own, files and queues included.
# lose_at_most_minutes, back_within_minutes: what the owner accepts. keep_days: a number, or forever with `why`.
# copy: every_minutes; by, what makes it; away, where it goes, off the machine and the account of the original;
# alert, who hears when it fails or does not start; kept_days. Or {none: why it needs no copy}.
# outlives: why copies may keep it longer than keep_days. enforced_by: the code that deletes it. due_from: the first
# date on which something has to be deleted, when no code does it yet. open: as above.
data:
  - name: stays
    lose_at_most_minutes: 30
    back_within_minutes: 120
    copy: {every_minutes: 15, by: ops/copy.sh, away: storage at a second provider, alert: the duty phone, kept_days: 30}
    keep_days: 1825
    enforced_by: src/Gate/Cleanup.cs
  - name: lane-sensor-readings
    copy: {none: only the last minute is used}
    keep_days: 2
    enforced_by: src/Gate/Cleanup.cs
# A restore older than this is as good as none.
restore_every_days: 90
# Restores of a real copy, done and measured. A rehearsal on made-up data is not one: [] until the first.
# evidence: the log or the record of it.
restores:
  - {done_on: 2026-11-05, of: [stays], minutes: 50, lost_minutes: 12, evidence: ops/restores/2026-11-05.md}
# Findings that were there already: still printed, but they do not fail the check. name: the one in square brackets.
# decision: the accepted decision that waives it, if any.
known:
  - {rule: OPS-R8, name: stays.copy.alert}
---

# resilience

What this project waits for and what it does without it; what data it holds, what copies them and for how long.
Written by the `resilience` skill; the keys above are read by a script.

## Notes

