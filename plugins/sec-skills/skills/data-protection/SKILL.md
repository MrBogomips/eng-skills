---
name: data-protection
description: "Keeps a census of the personal data a service stores: a class, a purpose and a retention time for every field, checked in CI against the data model. Reviews what reaches logs, outside services and replies, what is deleted when, encryption and access traces. Use to list or classify personal data (PII), decide how long to keep it and what deletes it, add a field about people, review privacy before a release, or say which we store and where it goes. Technical choices only, no legal compliance. Not for permissions (access-control), secrets, vulnerability scans or threat models."
metadata:
  minimum-model: Sonnet class or above
---

# Data protection

Needs a model of Sonnet class or above. On a less capable model, tell the person before going on.

This skill records technical choices and checks that the code follows them. It never says that a project complies with a
law, and never picks a legal basis. When a question is legal, name it and leave it to a person.

Paths to the skill's own files are relative to this skill's folder; every other path is relative to the project's root.

```sh
python3 "${CLAUDE_SKILL_DIR}/scripts/data_protection.py" skill-run    # first call of a run: prints a stamp
python3 "${CLAUDE_SKILL_DIR}/scripts/data_protection.py" config       # validate the tailoring
python3 .sec-skills/scripts/data_protection.py check <check-id>           # one check, see references/checks.md
python3 "${CLAUDE_SKILL_DIR}/scripts/data_protection.py" skill-run --since <stamp> --outcome ok|failed|not_run   # last call
```

Open every run of this skill with `skill-run` and close it with the last line, also when the work stops halfway: `ok`
when you delivered what was asked, findings included, `failed` when you stopped halfway, `not_run` when you could not
start. It records the run where `HARNESS_TRACE_DIR` points (names, times and outcome only). When the first call says
there is no trace folder, skip the last one.

Which section applies: "which data, where does it go" is a survey (5); "review" is a review (4); a census, a new field
about people, a class or a retention time is a setup (2); running the checks, or reading one that failed, is 3; an
exception or a changed retention time is also a decision (6).

## 1. Tailoring

Read `.sec-skills/data-protection.md`, or the path the project's `AGENTS.md` or `CLAUDE.md` gives: then pass it with
`--tailoring` to `config` and `check`, in CI too. The values are the keys of its YAML front matter; keep the keys you do
not know. If the file is missing, a survey and a review go on without it, and the review offers it at the end; a setup
proposes it from [assets/data-protection.md](assets/data-protection.md) with what the code and the documents show, and
asks the person, in one message with a recommendation for each, only for what they do not show. The file is committed
with the project. When nobody can answer, go on with the recommendation, write it under "To confirm" in the file and
list it in your reply. Then run `config`: it fails on a malformed value, and lists what nobody chose yet.

The tailoring chooses variants; it never waives a rule. An exception is a decision a person accepted, listed under
`exceptions`. One whose decision is missing or not accepted waives nothing, and the check of its rule fails on it; those
for SEC-D3 to SEC-D7 are read by the reviewer.

In a repository with several services, each service folder that has its own data model is a root of its own, with its
tailoring and census: pass it with `--root`. Several data models in one service share one census, with a prefix each.

## 2. Set up the census, or change a field

Read [references/rules.md](references/rules.md) and [references/checks.md](references/checks.md), which gives the format
of the census.

**One field, class or time.** Do the change that was asked, code included. With a census, update its entry in the same
change, run the checks and stop. Without one, say which class, purpose and retention you propose for the field, check
that no log, reply or call to another service now carries it by accident, and offer the census: do not set it up
unasked.

**The census.** The request is for the files: write them.

1. List every stored field, by reading the entities and their mapping: hidden columns, owned and embedded types, and
   copies of a record serialized into another one. "What counts as personal" in SEC-D1 says which are personal.
2. Write the census from [assets/personal-data.md](assets/personal-data.md), at the path `census` names. Give each
   personal field a class, a purpose and a retention time; put every other stored field under `not_personal`, one by
   one, so that a new field cannot go unseen. When a document and the code give different times, take the documented
   one, and report both: the finding that follows is about the code. A time nobody chose stays `null`, and the check
   reports it.
3. List under `destinations` who receives personal data outside the store: other services, exports, messages, replies of
   the operations. A log that receives it is a finding of SEC-D3, not a destination. A store the data model does not
   declare goes under `other_stores`.
4. Add the test that compares the census with the data model, from
   [assets/PersonalDataCensusTests.cs](assets/PersonalDataCensusTests.cs) (Entity Framework Core) or
   [assets/PersonalDataCensusTest.java](assets/PersonalDataCensusTest.java) (JPA with Hibernate and Spring Boot). Adapt
   what its first comment names, write its path in `census_test_file` and its command in `census_test`, run it, then add
   a field in a scratch copy and see it fail. With another data layer, write the same test on whatever declares the
   schema: it reads the names of the census, and writes the stored names, one per line, in the file
   `SEC_SKILLS_STORED_FIELDS` names. When nothing declares the schema, say that the list is not checked.
5. If `.sec-skills/scripts/sec_common.py` exists with another `SCRIPT_VERSION` than this skill's, propose updating the
   scripts of every sec-skills skill the project uses, and copy nothing until the person agrees: they share that folder,
   and scripts of different releases stop. Otherwise copy the `.py` files of [scripts/](scripts/) into
   `.sec-skills/scripts/`.
6. Run the three checks, fix what `census-values` and `census-complete` report and run them again. Name a file in
   `enforced_by` only when its code uses the time in `keep`, something starts it and it reaches every copy: otherwise
   leave it `null`, so that `retention-enforced` keeps failing, say what the code does instead, and offer to write it
   with its test. Never change or start a deletion unasked: it cannot be undone.
7. Propose one CI step for `census-values` and one for `retention-enforced`, on every pull request and on the
   integration branch, through the project's own CI conventions or skill when it has one. The census test runs with the
   project's tests: check that CI runs them, and leave `census-complete` out, which would run it twice. A retention time
   still open would block every pull request: say it, and let the person choose between fixing the code first and adding
   that step later. Propose required owners for `.sec-skills/`, the census and the decisions: who changes them changes
   the check.

## 3. Checks

Run each check of [references/checks.md](references/checks.md) with its own command, from this skill's folder with
`--root <project>` when the project has no copy of the scripts. `census-complete` runs the project's own code and can
take minutes: give the command that time. Report the outcome in the words the script prints: `failed`, `no findings on
the rules verified` or `not run: <reason>`. Never write "passed", "compliant" or that personal data is safe: the checks
measure only their own rules. Never count a check that did not run as clean.

Explain a finding from its row and its rule, and propose the correction.

## 4. Review

1. Run `census-values` and `retention-enforced` from this skill's folder with `--root <project>`: they only read, and
   without a tailoring they print `not run` and the reason. `census-complete` executes a command written in the project
   under review: leave it out, and report it as `not run: it executes the project's code`, unless the person has seen
   the command and agreed.
2. Hand the review to the `security-design-reviewer` agent with: skill `data-protection`, the commit (`git rev-parse
   --short HEAD`, with "uncommitted changes" when `git status --porcelain` prints any), today's date, the language of
   the person's request, the scope, the project's threat model when it has one, the paths of the tailoring and of the
   census, the decisions folder, the documents that promise something about data (privacy notice, README), the outputs
   of step 1 and the absolute path of this skill's folder. For a branch, add `git diff <base>...HEAD`: the agent cannot
   run git. Do not add your own assessment.
3. Give the person the agent's report as it is, in the reply, headings and closing block included.
4. If the agent cannot start or stops halfway, start it once more. If it fails again, read
   [../../agents/security-design-reviewer.md](../../agents/security-design-reviewer.md) and carry out the review
   yourself, with its steps and its report in the same shape, and say under "Not covered" that the review was not
   independent.

## 5. Survey

Read every entity, its mapping, and every place that logs, sends, returns, exports, deletes or encrypts data or records
who read it; then fill [assets/survey.md](assets/survey.md), with its headings, columns and order, and give it in the
reply, or in the file the person asked for. One row per personal field.

A survey describes: add no findings, severities, advice, or order of what to fix, and nothing that calls a fact missing,
weak or excessive. A difference between a document and the code is written as two facts, each with its `path:line`. In
one closing sentence, say that a review is what judges it.

## 6. Decisions

Changing a retention time or a class that is in force, and every exception, is a decision. Offer to record it as
proposed in the decision register of an installed plugin that keeps one (for example with an ADR skill); without one,
propose a file in `decisions_dir` with the fields that [references/checks.md](references/checks.md) lists. A register
that keeps them elsewhere, such as the status in the text, needs those keys in the front matter before an exception can
cite it. Write the proposal with `status: proposed`: a person accepts it, never this skill.
Once they have said so, record `accepted`.
