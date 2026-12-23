---
# Every value below is an example: replace it, or take its key away, then this line. Keep the other comments.
#
# The first five sum up the entries below. style: mixed when `how` has both calls and something else. delivery: the
# weakest guarantee a message here relies on; none when there are no messages. scheduler: a list when there are two.
style: mixed                         # synchronous | asynchronous-messaging | event-driven | mixed
consistency: strong-in-module-eventual-across   # strong-everywhere | strong-in-module-eventual-across | eventual-by-default
delivery: none                       # none | at-least-once | at-least-once-ordered
broker: none                         # the one in use, with its version, or none
scheduler: in-process-scheduler      # in-process-scheduler | external-scheduler | workflow-engine | none
# Facts that must be true at the same moment: one owner, one transaction; with a domain model, one aggregate.
together:
  - {facts: a packet has one borrower at a time, owner: catalog}
# One entry for each kind of data that goes from one sender to one receiver, between systems, processes or modules.
# id: <what>-to-<receiver>.
exchanges:
  - id: catalog-to-portal
    from: catalog
    to: regional portal
    how: poll                        # call | message | event (in the process) | webhook | poll | file
    carries: packets that can be lent, by change number
    lag: 1 day                       # how late the receiver may be before somebody is harmed; none for a call
    alarm: the portal's last request is older than 2 days    # who or what notices that the lag is passed
    lost: nothing is sent; the portal asks again from the last number it stored
    repeat: same number, same content; the portal keeps one row for each packet
    fails: the portal keeps the last number it stored and asks again    # where what cannot be processed goes
    order: by change number          # what an older one arriving later does, or: does not matter, because …
    state: planned                   # built | planned
jobs:
  - id: loan-due
    does: queues a mail for each loan due tomorrow
    when: every hour from 08:00, Europe/Rome    # or: on <what starts it>
    lag: the morning of the day it is due
    alarm: a loan due today and not told, on the daily report
    missed: the next run finds the same loans, until they are returned
    twice: marked as told in the transaction that queues the mail
    # resumes: for work that takes long, where its progress is stored and what a restart does
    state: planned
guide: docs/integration.md           # the document for people: the flow and the reasons
adr_dir: docs/adr                    # decisions; take it away when there is none
proposed: [catalog-to-portal]        # keys, or ids of entries, whose value nobody confirmed yet
language: en                         # of the guide, the reviews and the surveys
---

# Tailoring: integration-design

How the parts of this system exchange data. Read and written by the `integration-design` skill, read by the
`project-reviewer` agent. Nothing below the front matter is read by a script.

## Notes

What the keys cannot say. A waiver of a rule is a decision, not a note.
