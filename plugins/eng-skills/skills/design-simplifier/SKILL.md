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

1. The tailoring, `.eng-skills/design-simplifier.md` or the path the project's `AGENTS.md` / `CLAUDE.md` gives, if there
   is one. It holds what a design does not say and every review asks again: where the requirements are, who maintains
   the system, its size, the parts that are given. Without one, go on. Create it from
   [assets/tailoring.md](assets/tailoring.md) only when the user asks to keep these answers. The file is
   committed with the project.
2. The design: the files the user names, or the ones this session wrote. When there are none, ask which one. A design
   that is only in the conversation is first written to a temporary file outside the project, whole, with no comment of
   yours.
3. What it must do: requirements, specification, issue, accepted decisions. When nothing is written, list the
   requirements you understood in a second temporary file and mark them as such: the reviewer needs something to hold
   the design against.

## 2. Hand over

Start the `simplicity-reviewer` agent with: the repository root, the commit and the date, whether the design has changes
not committed, the paths collected in section 1, the decisions folder if any, the size in kilobytes of the existing
files the design is about, and the absolute path of this skill's folder. Do not say what you think of the design, and do
not defend it: the reading is worth something only when it does not start from the author's.

Give its report as it is, table and closing block included. Your own remarks, if any, go after it, below a horizontal
line. Remove the temporary files at the end, after section 3 when it applies.

## 3. Apply, when the user asks

Asked for a review, stop at the report. Asked to simplify the design, apply every correction except those of SIM-F1, in
the design's own files or, for a design that is only in the conversation, in the reply. "Decisions needed" and the
requirements nothing meets go to the user. Then read the table of requirements against the new text: a correction that
leaves a requirement without the part or the number that met it is taken back.
