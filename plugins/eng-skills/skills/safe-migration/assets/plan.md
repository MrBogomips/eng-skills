---
# Every value below is an example: replace it, or take its key away, then this line.
change: the field `cost` of a title is called `price`
way: phased                          # phased | one-step
# why: for one-step, how you know that nobody else uses the old form when this goes out
phase: add                           # add | move | remove | done: the one the code is in
owner: catalogue team                # who removes the old form
condition: no till older than 4.2 in the access log for 30 days
remove_by: 2027-06-30
removes: []                          # the migrations that remove the old form, by file name, when they exist
proposed: [owner, remove_by]         # keys nobody confirmed yet
---

# {The change, in a few words}

## Who uses the old form

| Who | Uses | Shown by | Can move when |
|---|---|---|---|
| {the copy of the service still running} | {reads and writes the column} | {path:line} | {the end of the release} |

{What the repository cannot show, and who can tell.}

## Phases

| Phase | What goes out | Goes on when | Way back, and how it was tried |
|---|---|---|---|
| add | {the new form beside the old one; what keeps them equal} | {what is true before the next phase} | {…} |
| move | {…} | {the `condition` above, and where to look it up} | {…} |
| remove | {what is dropped} | — | {none: what is lost} |

## The removal

{The text of the last migration and the code that goes. It is not in the migrations folder until its phase comes.}

## Log

{YYYY-MM-DD: phase, what was seen.}
