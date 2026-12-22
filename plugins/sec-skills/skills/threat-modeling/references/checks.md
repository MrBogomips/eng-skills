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
  `watch` names, and those the model names in `enters` and `enforced_by`. Each must be in `seen` with the fingerprint it
  has now. So a new controller, listener or client fails it wherever it is, and an edit elsewhere does not. It also
  finds marks that appear nowhere, a recorded file that is gone, a boundary with no threat and one that enters in no file.
- **`threats-handled`** reads each threat: an open one is a finding; a controlled one names invariants, and each
  invariant names the code that enforces it and a test, in files that exist; an accepted one names a decision that is
  accepted and lists SEC-T2. A class of findings left out has a reason.

`seen` records files: `python3 .sec-skills/scripts/threat_modeling.py seen --file <path> [<path> ...]`. It says that the
model was read again against them, so run it after doing that, and name only the files you read. Named on a file that is
gone, it drops it. `--all` is for the first writing, or after reading everything again. A pull request that changes a
fingerprint and not a word of the model is for its reviewer to question.

A mark is plain text, searched in the whole file, comments included. A way in whose code holds no mark is not seen: add
a mark, or name the file in `watch`. In a pattern, `*` stays in one folder and `**` crosses them. Hidden folders are
read only when `watch` gives the full path of a file, such as `.github/workflows/triage.yml`.

## The model

A Markdown file whose front matter holds these keys and no other, one entry per line. Identifiers are not used again
when an entry goes away. A value with a comma goes between double quotes.

| Key | Entry | What to write |
|-----|-------|---------------|
| `boundaries` | `{id: B1, boundary: booking site to service, verified: the site's key, unverified: "the guest's name, dates and wishes", agent_reads: true, enters: src/Hooks/BookingHook.cs}` | one per way in. `verified`: what is checked, and what it proves. `unverified`: what comes in all the same. `agent_reads`: whether a language model gets it. `enters`: one path or a list |
| `threats` | `{id: T1, boundary: B1, threat: a stranger posts bookings, severity: high, status: controlled, invariants: [I1], decision: null}` | one sentence: who does what, with which harm. `status`: `open`, `controlled` (by `invariants`) or `accepted` (by `decision`) |
| `invariants` | `{id: I1, invariant: no booking is stored without a valid key, enforced_by: src/Hooks/HookKey.cs, tested_by: tests/HookKeyTests.cs}` | what holds always. `enforced_by`, `tested_by`: one path or a list. An open threat may name an invariant still to be written, with both `null` |
| `finding_classes` | `{class: guest text reaches a tool, report: true, severity: high, why: the agent changes bookings}` | what reviewers look for here, and with `report: false` what they leave out; `why` is then required |
| `seen` | `{file: "src/Hooks/BookingHook.cs", print: "9f2c..."}` | written by `seen`, never by hand |

## Decisions

An accepted threat names a decision by its `id`: a Markdown file under `decisions_dir` with a front matter that holds
`id`, `status: accepted` and `realizes: [SEC-T2]`. An ADR with these keys counts, and so does a file written by hand,
once a person has accepted it. An exception to another rule is `{rule: SEC-T1, subject: src/Legacy/Import.cs, decision:
"0012"}` in the tailoring, with the first name in the finding as its subject. The checks read the status and not who
wrote it: required owners on that folder do the rest.
