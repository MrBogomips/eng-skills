---
name: codebase-conventions
description: "Writes down the conventions of a codebase (names, folders, style, analyzers) and what keeps each one, a tool or a reader; decides one repository or several and the folders of each part. Use when conventions are to be written, checked by a tool or changed, when a part such as a frontend or a shared library is added, when a branch is to be checked against them, or when asked which ones it follows. Adds a tailoring file, `.eng-skills/codebase-conventions.md`. Not for layers (clean-architecture), modules (ddd-architect), pipelines, what to test, or the wording of comments."
metadata:
  minimum-model: Sonnet class or above
---

# Codebase conventions

Needs a model of Sonnet class or above. On a less capable model, tell the user before going on.

You already read conventions from code well. What goes missing is what keeps them: nobody says which ones a tool checks,
advice of yours stands in the document as if the code followed it, and each session puts the text in another file and
another shape. This skill fixes the place, the table and the marks.

Rules have identifiers and fixed severities in [references/rules.md](references/rules.md): follow them when you write,
cite them in a review, never in a survey, and never change a severity. Paths to the skill's own files are relative to
this skill's folder; every other path is relative to the target project's root.

First, run `python3 "${CLAUDE_SKILL_DIR}/../../scripts/record_run.py" start --skill codebase-conventions`. If it prints
a time, call the same script before the final reply, for whatever reason: `end --skill codebase-conventions --started
<that time> --outcome <outcome> --mode <mode>`. The outcome is `ok` when the work was done, findings or not, `failed`
when an error stopped it, `not_run` when it could not start. If it prints nothing, there is no run to record.

| The request | Mode | Do |
|---|---|---|
| Does this code or branch follow the conventions? | `review` | section 3 |
| Which conventions does the project follow? | `survey` | section 4 |
| Write, change or enforce them; where does a new part go? | `design` | sections 1 and 2 |

## 1. The record and the guide

Two files. The guide repeats of the record only each folder with what it holds, and each tool with its rule and
configuration file:

- The **record**, `.eng-skills/codebase-conventions.md` or the path the project's `AGENTS.md` / `CLAUDE.md` gives, holds
  the choices: where the guide is, which tools check what, one repository or several, the folder of each part. The
  values are the keys of its YAML front matter; keep the keys you do not know. When there is none, create it from
  [assets/tailoring.md](assets/tailoring.md), whose values are all examples, and tell the user. The file is
  committed with the project.
- The **guide**, the document people read, holds the conventions. It is the project's own when there is one, otherwise
  `CONTRIBUTING.md`, from [assets/guide.md](assets/guide.md). When the conventions are already in `AGENTS.md` or
  `CLAUDE.md`, that file is the guide; when one of them exists and is not the guide, one line in it sends there. Do not
  create one for this. In a guide that exists, the table holds the conventions you write; the rest stays as it is.

Take what is decided from the project's documents, its configuration (`.editorconfig`, analyzers, formatters, build
files) and its code. Ask the user, in one message, only for what a person knows: which of two ways is the one for new
code, who else releases or reads a part. When nobody can answer, choose, name the key or the entry in `proposed`, or
mark the row of the guide **proposed**, and say so.

A question, such as one repository or two, is answered first, from who works on what and what is released together; the
record is then offered, not written.

The tailoring never waives a rule. A waiver is an accepted decision whose `realizes` names the rule and whose text
allows what the rule forbids.

## 2. Design

1. Write a convention only when it changes what somebody would type. What the platform or its formatter already decides
   is one line that names it.
2. Each row of the guide has the place to copy from, a path with the name of a type or a method, and what keeps it.
   With a single example in the code, the row says so; a new one with no example has `none yet`.
3. A convention that the code does not follow today is marked **new**, in the guide and not only in the reply, and is
   there only because the user asked for it or because two ways live side by side. Your other advice goes in the reply.
4. When two ways live side by side, the guide names the one for new code and where the other still is. Moving the old
   code is another piece of work.
5. *Kept by* is a tool that runs in CI, with its rule and its configuration file, or `review`. Look at what the build
   really runs before you name a tool. For a convention that a tool could keep, add an entry with `state: planned` to
   `checks` in the record and, unless the user asked for the tool, its id to `proposed`. Configure tools only when the
   user asked for it: then run them on the code as it is, say how many places they report, and never leave the build red
   or turn a rule off without its reason.
6. For the parts, give in `parts` the folder, what it holds, who releases it and which command builds and tests it. A
   new part goes in the build that CI runs in the same change that creates it. Do not move folders or create empty ones
   unless the user asked. Say what would make the choice wrong.
7. Defects you meet are for the reply, not for the guide. Layers and dependencies between them belong to
   `clean-architecture`, modules to `ddd-architect`, what is tested and how to `test-strategy`, comments to
   `technical-writing`, jobs of CI to `delivery`, of the `ops-skills` plugin, or to `cicd-pipelines`, its earlier form:
   when the project has their record or document, the guide links to it. Offer the choice of one repository or several to the project's decision register, through the `adr` skill when
   it is installed.
8. Read both files again: valid YAML, no example left, every path opens, every rule held or named in the reply. The
   reply says how many conventions a tool keeps and how many only a reader does.

## 3. Review

Read the tailoring at the path section 1 gives, and never create it here. Take the branch, against its merge base with
the default branch; paths or the whole project when the user says so.

Hand the review to the `project-reviewer` agent with: the absolute path of this skill's folder, the repository root, the
commit and the date, the scope (the base of the branch and the output of its diff, since the agent has no shell, or the
paths), the tailoring's path or "none", the guide's path or "none", the decisions folder if any. Do not add your own
assessment. Give its report as it is, table and closing block included; your own remarks, if any, go after it, below a
horizontal line. A review writes nothing in the project.

## 4. Survey

With the tailoring found as in section 3, and the whole project unless the user names paths, fill the report of
[references/survey.md](references/survey.md): it describes, with `path:line`, and judges nothing. The report is the
reply, and nothing is written in the project. A defect met on the way goes in no section: add, below a horizontal line,
one sentence that says where there is something to look at, and offers a review.

## Example

A library that reads weather stations, in Python, has twelve decoders. Ten return a frozen dataclass, two a dictionary.
The guide gets a row: "a decoder returns a frozen dataclass", copy from `decoders/vaisala.py`, `decode`, kept by review;
below it, that `davis.py` and `oregon.py` still return dictionaries. Names and line length are one row: "what `ruff`
says", with its configuration in `pyproject.toml` and the job that runs it. That every public function has a type is
written nowhere in the build, though most have one: the row is kept by review, and `checks` gets `mypy`, `planned`. "No
function over thirty lines" was the writer's own idea: it is in the reply, not in the guide.
