---
checks:
  - id: census-values
    run: "python3 .sec-skills/scripts/data_protection.py check census-values"
    rules: [SEC-D1]
  - id: census-complete
    run: "python3 .sec-skills/scripts/data_protection.py check census-complete"
    rules: [SEC-D1]
  - id: retention-enforced
    run: "python3 .sec-skills/scripts/data_protection.py check retention-enforced"
    rules: [SEC-D2]
---

# Data protection checks

Each check runs with one command from the project root, on the copy of the skill's scripts in `.sec-skills/scripts/`, so
that it runs in CI without the plugin. Python 3.9 or later, no network of its own.

| Exit status | Outcome printed | Meaning |
|-------------|-----------------|---------|
| 0 | `no findings on the rules verified` | the check ran and found nothing on the rules it verifies |
| 1 | `failed` | at least one finding |
| 2 | `not run: <reason>` | no tailoring, no census, a value or a file it cannot use, a test that did not run |

Every report opens with what it does not cover, lists the rules it verifies and those it leaves to others, and ends
with a block a script can read. A finding waived by an accepted decision is under "Project exceptions", carries the
decision in `waived_by` and does not fail the check.

## What each check does

- **`census-values`** reads the census: every personal field has a class and a retention time the tailoring defines, and
  a purpose; no field is listed twice; every destination has a purpose and gets only fields of the census. It takes less
  than a second.
- **`census-complete`** runs the project's own test, with the command in `census_test`, without a shell. The test compares the
  census with the model the data framework builds, so it builds the project and takes as long as that. A build error, or
  a filter that matches no test, is `not run`, and so is a command that hides
  the summary of the test runner (`-q`). In CI the test already runs with the others: leave this check out there.
- **`retention-enforced`** reads the tailoring: every retention time a field uses names the file of the code that
  enforces it and the file of its test, and both exist. Whether they do what the rule says is for the reviewer.

The test sees what the model declares. It does not see tables written with plain SQL, documents, files, caches or
queues: list those under `destinations`, or in the census test when something declares them.

## The census

A Markdown file whose front matter holds:

| Key | Entries |
|-----|---------|
| `fields` | `{field: Guest.Email, class: contact, purpose: booking confirmation, retention: guest-12m}`, `field` first, one per line |
| `not_personal` | the other stored fields, one per line; no wildcards, because a new field would hide behind one |
| `destinations` | `{destination: mail service, fields: [Guest.Email], purpose: booking confirmation}` |

A field is `Entity.Field`, and `Entity.Part.Field` inside an owned or embedded type, as the test prints it.

## Decisions an exception can name

An exception is `{rule: SEC-D2, subject: guest-12m, decision: "0012"}` in the tailoring. The subject is the field, the
retention time or the destination the finding opens with. The decision is a Markdown file under `decisions_dir` with a front
matter that holds `id` (as `exceptions` writes it), `status: accepted` and `realizes`, a list that contains the rule. An ADR
has them; a file written by hand counts the same, once a person has accepted it.
