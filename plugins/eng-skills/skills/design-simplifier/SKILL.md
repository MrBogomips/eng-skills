---
name: design-simplifier
description: "Challenges a design before it is built: what no requirement needs, what is bigger than its load, copies kept in step, long setups, files an agent cannot read in small parts, and requirements nothing meets. Use when a design, a specification, a plan or a file layout is to be simplified or checked for overengineering, or is finished and about to be built. Proposes cuts and shows, requirement by requirement, that nothing is lost. Adds a tailoring file, `.eng-skills/design-simplifier.md`, only when asked to keep settings. Not for simplifying code, choosing an architecture, or proofreading."
metadata:
  minimum-model: Sonnet class or above
---

# Design simplifier

Needs a model of Sonnet class or above. On a less capable model, tell the user before going on.

You already see most needless parts. What goes missing is the proof that a cut loses nothing, the look at files as an
agent opens them, and a report that can be compared with the next one. A separate reviewer gives all three.

Paths to the skill's own files are relative to this skill's folder; every other path is relative to the target project's
root.

## 1. Collect

1. The design: the files the user names, or the ones this session wrote. A design that is only in the conversation is
   first written to a temporary file outside the project, whole, with no comment of yours.
2. What it must do: requirements, specification, issue, accepted decisions. When nothing is written, list the
   requirements you understood in a second temporary file and mark them as such: the reviewer needs something to hold
   the design against.
3. The tailoring, `.eng-skills/design-simplifier.md` or the path the project's `AGENTS.md` / `CLAUDE.md` gives, if there
   is one. It holds what a design does not say and every review asks again: who maintains the system, its size, the
   parts that are given. Without one, go on. Create it from [assets/tailoring.md](assets/tailoring.md) only when the
   user asks to keep these answers.

## 2. Hand over

Start the `simplicity-reviewer` agent with: the repository root, the commit and the date, the paths collected in step 1,
the decisions folder if any, and the absolute path of this skill's folder. Do not say what you think of the design, and
do not defend it, above all when you wrote it.

Give its report as it is, table and closing block included. Your own remarks, if any, go after it, below a horizontal
line. Remove the temporary files.

## 3. Apply, when the user asks

Asked for a review, stop at the report. Asked to simplify the design, apply the cuts whose requirements all stay met, in
the design's own files, and leave each "Decision needed" to the user. Then go through the table of requirements again on
the new text: each row must name a part that is still there. A cut that breaks a row is taken back.

A requirement the design does not meet is not a cut: report it, and add a part for it only when the user agrees.
