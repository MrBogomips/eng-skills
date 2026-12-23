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
| 2 | `not run: <reason>` | no tailoring, no census, a value or an entry it cannot use, a test that did not run |

Every report opens with what it does not cover, lists the rules it verifies and those it leaves to others, and ends with
a block a script can read. A finding waived by an accepted decision is under "Project exceptions", carries the decision
in `waived_by` and does not fail the check.

## What each check does

- **`census-values`** reads the census: every personal field has a class and a retention time the tailoring defines, and
  a purpose; no field is listed twice; every destination has a purpose and gets only personal fields of the census; the
  file in `census_test_file` exists, reads this census and shows none of the usual ways to switch a test off or to skip
  it. It takes less than a second.
- **`census-complete`** runs the project's own test, with the command in `census_test`, from the project root and
  without a shell. **It executes code of the project**: never run it on a branch nobody has read. The test writes the
  names of the stored fields in the file that the variable `SEC_SKILLS_STORED_FIELDS` names, and the check compares them
  with the census. Without that file the outcome is `not run`: a build error, a filter that matches no test, a skipped
  test, a result taken from a cache, a command that takes more than 15 minutes. A test that fails while the census
  matches is `failed`. With Gradle, add `--rerun-tasks`: a change of the census alone does not run the test again. A
  test in a container needs the variable and its folder. In CI the test already runs with the others: leave this check
  out there.
- **`retention-enforced`** reads the tailoring: every retention time a field uses names the code that enforces it and a
  test of it, in files that exist. Both keys take one path or a list, one for each copy of the data. While a field has
  no time the tailoring defines, the outcome is `not run`: `census-values` says which. Whether the code does what the
  rule says is for the reviewer.

## The census

A Markdown file whose front matter holds these keys and no other:

| Key | Entries, one per line |
|-----|---------|
| `fields` | `{field: Guest.Email, class: contact, purpose: booking confirmation, retention: guest-12m}`, with `field` first |
| `not_personal` | the names of the other stored fields; no wildcards, because a new field would hide behind one |
| `other_stores` | personal data the data model does not declare, such as a table written with plain SQL, files or a cache with data of its own: `{store: scan folder, field: Scan.Passport, class: restricted, purpose: police register, retention: guest-12m}`, with `store` first. No test compares them |
| `destinations` | `{destination: mail service, fields: [Guest.Email], purpose: booking confirmation}` |

A field is `Entity.Field`, and `Entity.Part.Field` inside an owned or embedded type, as the test prints it:
`Entity.Field.$key` is the key of a map, and `_` stands for characters the census cannot write. Entities that read a
view are listed too: they show the same data. Put a value that contains a comma, a colon, a bracket, a
brace or a `#` between double quotes.

## Decisions an exception can name

An exception is `{rule: SEC-D2, subject: guest-12m, decision: "0012"}` in the tailoring. The subject is the first name
in the finding, alone: a field, a retention time, a destination. For a finding on the census test it is the path in
`census`, and the exception covers every problem with that test. The decision is a Markdown file under `decisions_dir`
with a front matter that holds `id` (as `exceptions` writes it), `status` and `realizes`, a list that contains the rule.
After the day in `until`, when it has one, it waives nothing. A proposal has `status: proposed` and waives nothing:
write `accepted` only after a person has accepted it. An ADR with these keys counts, and so does a file written by hand.
The check reads the status and not who wrote it: required owners on that folder do the rest.
