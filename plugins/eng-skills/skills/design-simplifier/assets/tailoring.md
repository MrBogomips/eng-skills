---
# Every value below is an example: replace it, or take its key away, then this line. Keep the other comments.
#
# Where the requirements and the accepted decisions are.
requirements: [docs/requirements.md]
adr_dir: docs/adr                    # take it away when there is none
# Who keeps the system running, and how much time they have.
maintainers: two people, in office hours
# The size the system must bear, today and at the most.
size: 300 seed packets, 100 loans a month, never more than 1000
# Parts that are not up for discussion, each with its reason.
given:
  - {what: MySQL, why: the hosting of the association includes it}
# The most an agent should have to open for one step, in kilobytes.
file_budget_kb: 40
language: en                         # of the report
---

# Tailoring: design-simplifier

What a review of a design needs to know and a design does not say. Read by the `design-simplifier` skill and by the
`simplicity-reviewer` agent.

## Notes
