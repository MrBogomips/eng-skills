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
  - facts: a copy in the shop is sold once
    owner: sales
# One entry for each kind of data that goes from one sender to one receiver, between systems, processes or modules.
# id: <what>-to-<receiver>.
exchanges:
  - id: prices-to-shop
    from: publishers' price service
    to: shop
    how: file                        # call | message | event (in the process) | webhook | poll | file
    carries: new prices, by title
    lag: before the shop opens at 09:00    # how late the receiver may be before somebody is harmed; none for a call
    alarm: no file loaded today at 08:30    # the condition that shows the lag is passed, and who sees it
    lost: every file holds all the prices, so the next one makes up for it
    repeat: the price of a title is replaced, and the file's number is stored with the prices
    fails: a file that cannot be read is kept in `rejected/`, and the prices stay as they were
    order: a file with a lower number than the last one loaded is skipped    # or: does not matter, because …
    state: built                     # built | planned
jobs:
  - id: load-prices
    does: loads the price files
    when: every 15 minutes from 05:00, Europe/Rome    # or: on <what starts it>
    lag: before the shop opens at 09:00
    alarm: the same as prices-to-shop
    missed: the next run loads whatever file has no row in `price_file`
    twice: the file's number goes in a unique column, in the transaction that loads the prices
    # resumes: for work that takes long, where its progress is stored and what a restart does
    state: planned
guide: docs/integration.md           # the document for people: the flow and the reasons
adr_dir: docs/adr                    # decisions; take it away when there is none
proposed: [prices-to-shop]        # keys, or ids of entries, whose value nobody confirmed yet
language: en                         # of the guide, the reviews and the surveys
---

# Tailoring: integration-design

How the parts of this system exchange data. Read and written by the `integration-design` skill, read by the
`project-reviewer` agent. Nothing below the front matter is read by a script.

## Notes

What the keys cannot say. A waiver of a rule is a decision, not a note.
