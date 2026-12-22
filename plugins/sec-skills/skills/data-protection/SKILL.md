---
name: data-protection
description: "Keeps a census of the personal data a service stores: a class, a purpose and a retention time for every field, checked in CI against the data model. Reviews what reaches logs, outside services and replies, what is deleted when, encryption and access traces. Use to list or classify personal data, decide how long to keep it, add a field about people, review privacy before a release, or answer which personal data we store and where it goes. Technical choices only, no legal compliance. Not for permissions (access-control), secrets, vulnerability scans or threat models."
metadata:
  minimum-model: Sonnet class or above
---

# Data protection

Needs a model of Sonnet class or above. On a less capable model, tell the person before going on.

This skill records technical choices and checks that the code follows them. It never says that a project complies with a
law, and never picks a legal basis: when a question is legal, name it and leave it to a person.

Paths to the skill's own files are relative to this skill's folder; every other path is relative to the project's root.

```sh
python3 "${CLAUDE_SKILL_DIR}/scripts/data_protection.py" skill-run    # first call of a run: prints a stamp
python3 "${CLAUDE_SKILL_DIR}/scripts/data_protection.py" config       # validate the tailoring
python3 .sec-skills/scripts/data_protection.py check <check-id>           # one check, see references/checks.md
python3 "${CLAUDE_SKILL_DIR}/scripts/data_protection.py" skill-run --since <stamp> --outcome ok|failed|not_run   # last call
```

Open every run of this skill with `skill-run` and close it with the last line, also when the work stops halfway: it
records the run where `HARNESS_TRACE_DIR` points (names, times and outcome only). When the first call says there is
no trace folder, skip the last one.

Which section applies: "which data, where does it go" is a survey (5); "review" is a review (4); a census, a new field
about people, a class or a retention time is a setup (2); running the checks, or reading one that failed, is 3;
an exception or a changed retention time is also a decision (6).

## 1. Tailoring

Read `.sec-skills/data-protection.md`, or the path the project's `AGENTS.md` or `CLAUDE.md` gives: then pass it to every
command with `--tailoring`. The values are the keys of its YAML front matter; keep the keys you do not know. If the
file is missing, a survey and a review go on without it, and the review offers it at the end; a setup proposes it from
[assets/data-protection.md](assets/data-protection.md) with what the code and the documents show, and asks the person,
in one message with a recommendation for each, only for what they do not show. A choice nobody can make yet is `null`,
and you list it as open. Then run `config`: it fails on a value the checks cannot use.

The tailoring chooses variants; it never waives a rule. An exception is a decision a person accepted, listed under
`exceptions`: the checks read the decision file and ignore an exception whose decision is not accepted.

## 2. Set up the census, or change a field

Read [references/rules.md](references/rules.md). Show the new files as a diff before writing them, unless the person
asked for them outright.

1. List every stored field by reading the entities and their mapping: hidden columns, owned and embedded types, links
   to a person without a relation, and copies of a record serialized into another one. A field is personal when it says
   something about a person who can be told apart, alone or through what it is linked to: what someone borrowed, bought
   or wrote counts, and so does free text.
2. Write the census from [assets/personal-data.md](assets/personal-data.md), at the path `census` names. Give each personal
   field a class, a purpose and a retention rule; put every other stored field under `not_personal`, one by one, so that a
   new field cannot go unseen. Classes and times are the person's choice: propose them, and list what you proposed in your
   reply. When a document and the code give different times, report both and take the documented one as the rule: the
   finding that follows is about the code.
3. List under `destinations` what receives personal data outside the store: other services, logs, exports, messages, and
   the replies of the operations.
4. Add the test that compares the census with the data model, from
   [assets/PersonalDataCensusTests.cs](assets/PersonalDataCensusTests.cs) (Entity Framework Core) or
   [assets/PersonalDataCensusTest.java](assets/PersonalDataCensusTest.java) (JPA with Spring Boot): adapt it as its first
   comment says, write its command in `census_test`, run it, then add a field in a scratch copy and see it fail. With another data layer, write the
   same test on whatever declares the schema, with the same class name and messages; when nothing does, say that the list
   is not checked.
5. Copy the files of [scripts/](scripts/) into `.sec-skills/scripts/` and run the three checks. A retention rule with no
   code behind it stays a finding: say so, and offer to write the code and its test. Do not change or start a
   deletion on your own, because it cannot be undone.
6. Propose one CI step for `census-values` and one for `retention-enforced`, on every pull request and on the integration
   branch, through the project's own CI conventions or skill when it has one. The census test runs with the project's
   tests: check that CI runs them, and do not add `census-complete` to it, which would run the test twice. A check that
   fails today for an open retention rule would block every pull request: say it, and let the person choose between
   fixing the code first and adding the step later.

If a copy of the scripts exists and is of another release, propose the update for every sec-skills skill the project
uses: they share that folder, and scripts of different releases stop.

## 3. Checks

Run each check of [references/checks.md](references/checks.md) with its own command and report the outcome in the
words the script prints: `failed`, `no findings on the rules verified` or `not run: <reason>`. Never write "passed",
"compliant" or that personal data is safe: the checks measure only their own rules. Never count a check that did not
run as clean.

## 4. Review

1. When there is a tailoring, run the three checks from this skill's folder with `--root <project>`, without writing
   anything in the project. Keep every output, `not run` included.
2. Hand the review to the `security-design-reviewer` agent with: skill `data-protection`, the commit (`git rev-parse
   --short HEAD`) and today's date, the scope, the paths of the tailoring and of the census, the decisions folder, the
   documents that promise something about data (privacy notice, README), the outputs of step 1 and the absolute path of
   this skill's folder. For a branch, add `git diff <base>...HEAD`: the agent cannot run git. Do not add your own
   assessment.
3. Give the person the agent's report as it is, in the reply, headings and closing block included.

## 5. Survey

Read every entity, its mapping, and every place that logs, sends, returns, exports or deletes data; then fill
[assets/survey.md](assets/survey.md), with its headings, columns and order, and deliver it. When the project has a census,
take classes and retention from it, and list a stored field it lacks as `not in the census`.

A survey describes: add no findings, severities, advice, or order of what to fix, and no words such as "too much" or
"should". A difference between a document and the code is written as two facts, each with its `path:line`. In one closing
sentence, say that a review is what judges it.

## 6. Decisions

Changing a retention time or a class that is in force, and every exception, is a decision. Offer to record it as
proposed in the decision register of an installed plugin that keeps one (for example with an ADR skill); without one,
propose a file in `decisions_dir` with the fields that [references/checks.md](references/checks.md) lists. A person
accepts it, never this skill.
