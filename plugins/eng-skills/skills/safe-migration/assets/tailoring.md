---
# Every value below is an example: replace it, then take this line away. Keep the other comments.
plans: docs/changes                  # one file for each change in progress; finished ones stay, with phase: done
migrations: src/main/resources/db/migration    # one folder, or [one, two]; none when there is no database
base_ref: origin/main                # what a branch is compared with
read_by_hand: []                     # migrations the check cannot read and somebody did: they remove nothing
adr_dir: docs/adr                    # decisions; take it away when there is none
language: en                         # of the plans, the reviews and the surveys
---

# Tailoring: safe-migration

How this project changes what others use. Read by the `safe-migration` skill, by the `project-reviewer` agent and by
`change_plans.py`.

## Notes

What the keys cannot say. A waiver of a rule is a decision, not a note.
