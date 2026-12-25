---
# Every value below is an example: replace it, or take its key away, then this line. Keep the other comments.
plan: docs/modernization.md          # where the plan is, or will be
steps: commits                       # commits | pull-requests: how the steps are kept apart
pinned_with: pytest, through the pages, in tests/today    # the tests of what the code does today: tool, entry point, folder
run: pytest tests/today              # the command that runs them
# Old and new in use together. An entry goes when the old one is gone.
coexisting:
  - id: fines
    old: pages/loan.py, the fine inside the page
    new: fines/fine.py
    ends_when: no page computes a fine by itself
    owner: the lending desk team
    remove_by: 2031-02-11
adr_dir: docs/adr                    # decisions; take it away when there is none
proposed: [steps]                    # keys, or ids of entries, whose value nobody confirmed yet
language: en                         # of the plan and of the reviews
---

# Tailoring: legacy-modernization

How this project changes code that has no tests. Read and written by the `legacy-modernization` skill, read by the
`project-reviewer` agent. Nothing here is read by a script.

## Notes

What the keys cannot say. A waiver of a rule is a decision, not a note.
