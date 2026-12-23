---
checks:
  - id: model-current
    run: "python3 .sec-skills/scripts/threat_modeling.py check model-current"
    rules: [SEC-T1]
  - id: threats-handled
    run: "python3 .sec-skills/scripts/threat_modeling.py check threats-handled"
    rules: [SEC-T2, SEC-T4]
---

# Threat model checks

Each check runs with one command from the project root, on the copy of the skill's scripts in `.sec-skills/scripts/`, so
that it runs in CI without the plugin. Python 3.9 or later, no network, no build; each takes seconds.

| Exit status | Outcome printed | Meaning |
|-------------|-----------------|---------|
| 0 | `no findings on the rules verified` | the check ran and found nothing on the rules it verifies |
| 1 | `failed` | at least one finding |
| 2 | `not run: <reason>` | no tailoring, no model, a value or an entry it cannot use |

Every report opens with what it does not cover, lists the rules it verifies and those it leaves to others, and ends with
a block a script can read. An accepted threat, or a finding an accepted decision waives, is under "Project exceptions",
carries the decision in `waived_by` and does not fail the check.

## What each check does

- **`model-current`** lists the files the model depends on: those under `source` that contain one of the `marks`, those
  `watch` names, and those the model names in `enters`, `enforced_by` and `tested_by`. Each must be recorded with the
  fingerprint it has now. So a new controller, listener or client under `source` that holds a mark fails it, and an edit
  to any other file does not. It also finds a `marks` list of which nothing appears, a `watch` entry that matches no
  file, a boundary an agent reads while `watch` is empty, a recorded file that is gone, a boundary with no threat and
  one that enters in no file. One mark that matches nothing, among others that do, is not reported: search for each you
  add.
- **`threats-handled`** reads each threat. An open one does not fail the check: every report names it under "Not
  covered", first. A controlled one names invariants, and each invariant names the code that enforces it and a test, in
  two files that exist. An accepted one names a decision as in "Decisions" below. A class of findings left out has a
  reason.

`seen` records files: `python3 .sec-skills/scripts/threat_modeling.py seen --file <path> [<path> ...]`. It says that the
model was read against them, so run it after doing that, and name only the files you read. Named on a file that is gone,
it drops it. `--all` works once, for the first writing. The fingerprints are in a file beside the tailoring,
`.sec-skills/threat-modeling.seen`, committed, one line per file: the model changes only when what it says does. After a
merge or a rebase with a conflict there, read the files in conflict and run `seen --file` on them: it repairs the list.

A mark is plain text, searched in the whole file, comments included. A way in whose code holds no mark is not seen: add
a mark, or name the file in `watch`. In a pattern, `*` stays in one folder and `**` crosses them. Hidden folders outside
`source` are read when a pattern names them, such as `.github/workflows/*.yml`. The files are those git tracks or would
add, submodules included, whatever their folder is called; without git, tool folders and build output are left out. A
symbolic link stands for the files of the project it leads to, and stops the check when it leads elsewhere. `marks` may
be empty for a project that has none, such as one whose only way in is a workflow: `watch` then says what to follow.

## The model

A Markdown file whose front matter holds these keys, one entry per line; a key no check reads is named in the report,
also inside an entry. Identifiers are not used again when an entry goes away. A value with a comma, a colon, a bracket,
a brace or a `#` goes between double quotes.

| Key | Entry | What to write |
|-----|-------|---------------|
| `boundaries` | `{id: B1, boundary: booking site to service, verified: the site's key, unverified: "the guest's name, dates and wishes", agent_reads: true, enters: src/Hooks/BookingHook.cs}` | one per way in. `verified`: what is checked, and what it proves, or `nothing`. `unverified`: what comes in all the same. `agent_reads`: whether a language model gets it. `enters`: one path or a list |
| `threats` | `{id: T1, boundary: B1, threat: a stranger posts bookings, severity: high, status: controlled, invariants: [I1], decision: null}` | one sentence: who does what, with which harm. `severity`: `high`, `medium` or `low`, no other word. `status`: `open`, `controlled` (by `invariants`) or `accepted` (by `decision`) |
| `invariants` | `{id: I1, invariant: no booking is stored without a valid key, enforced_by: src/Hooks/HookKey.cs, tested_by: tests/HookKeyTests.cs}` | what holds always. `enforced_by`, `tested_by`: one path or a list. An open threat may name an invariant still to be written, with both `null`. `threats-handled` reads only the invariants of controlled threats |
| `finding_classes` | `{class: guest text reaches a tool, report: true, why: the agent changes bookings}` | what reviewers look for here, and with `report: false` what they leave out; `why` is then required |

## Decisions

An accepted threat names a decision by its `id`: a Markdown file under `decisions_dir` whose front matter holds

- `id`, and `status`: `proposed` until a person has accepted it, which waives nothing, then `accepted`;
- `realizes: [SEC-T2]`, and `accepts: [T3]`, the threats it accepts by identifier: a decision about one does not cover
  another;
- `deciders`: who takes the risk;
- `until: 2030-01-31`, optional: the last day it holds. The day after, the threat fails the check.

An ADR with these keys counts, and so does a file written by hand.

An exception to another rule is `{rule: SEC-T1, subject: src/Legacy/Import.cs, decision: "0012"}` in the tailoring, with
the first name in the finding as its subject, and an accepted decision that lists the rule in `realizes`; `until` holds
here too, `accepts` and `deciders` are not read. For SEC-T3, which no check reads, the subject is the agent's action,
such as the tool's name, and the reviewer applies it. SEC-T2 takes no exception, for a threat or an invariant: reviewers
read the model, and would not see it. The checks read the status and not who wrote it: required owners on that folder do
the rest.
