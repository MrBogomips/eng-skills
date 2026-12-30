---
summary: Keeps a census of the personal data a service stores - class, purpose and retention per field - checked in CI against the data model, and reviews or surveys what is logged, sent, kept and deleted.
---

# data-protection

Every field of the data model is in a committed census: personal ones with a class, a purpose and a retention time, the
others listed as not personal. A test of the project fails when a stored field is missing from it. The skill also
reviews personal data handling against seven rules with fixed severities, or surveys it without judging.

## Why

A capable model finds the personal data of a service when asked, copies and hidden columns included. What changes each
time is everything else: where the list is, its shape, the scale of sensitivity, a checker written anew, the sections of
a review. Asked only what is stored, it starts proposing fixes. The skill fixes those choices, ships the test, and ties
each retention time to the code that enforces it. Reviews go to an agent that has not seen the code being written.

## Use cases

### Know when a new field is personal

- **Context:** the data model grows, and nobody says which fields are about people.
- **Action:** ask for the list of the personal data you store, and for CI to complain about a field nobody classified.
- **Result:** the census, a test that compares it with the data model, and the classes and times left to confirm.

### Review personal data before a release

- **Context:** the service logs, exports and sends data about people, and the privacy notice promises a time.
- **Action:** ask for a review of how it handles personal data.
- **Result:** an independent report on what is logged, sent, kept and deleted, compared with what the documents promise.

## How

- **Choices stay yours.** The skill proposes classes and retention times, and writes down which ones nobody confirmed.
- **It deletes nothing.** A retention time without code that enforces it stays a finding until you have that code
  written: in CI it blocks pull requests, so add `retention-enforced` there when the times are in place.
- **`census-complete` runs your code.** It executes the test command written in the settings: do not run it on a branch
  nobody has read. A review leaves it out unless you agree.
- **Reviews need the plugin's agent**, `security-design-reviewer`: install the whole plugin.

## Usage

Ask in your own words; Claude Code picks the skill:

```text
list the personal data we store and make CI complain when someone adds a field without saying what it is
review how this service handles personal data before we release it
which personal data does this service store, and where does it go?
```

Run a check from the project root:

```sh
python3 .sec-skills/scripts/data_protection.py check census-values
```

`--root <folder>` checks one service of a repository that holds several; `--tailoring <file>` names settings kept
elsewhere.

## Configuration

`.sec-skills/data-protection.md`, proposed when the skill sets up the census. A survey or a review does not create it; a
review offers it at the end. The file is committed with the project. A line in the project's `AGENTS.md` can move it:
then pass `--tailoring <file>` to every check, in CI too.

| Key | In the template | Meaning |
|---|---|---|
| `census` | `docs/security/personal-data.md` | where the census is |
| `census_test`, `census_test_file` | none | the command that runs the census test alone, and its file |
| `classes` | `contact`, `private`, `restricted` | the scale; for each class, whether to encrypt it and trace access to it |
| `retention` | empty | named times, with the code that enforces each one and its test |
| `decisions_dir` | `docs/adr` | where the project's decisions are |
| `exceptions` | empty | accepted decisions that waive a rule for one field, time or destination |

## Inputs and outputs

- **Settings file**: `.sec-skills/data-protection.md` (see [Configuration](#configuration)).
- **Census**: `docs/security/personal-data.md` in the template, written by the skill and committed: one line per stored
  field, the stores the model does not declare, and who receives personal data.
- **Census test**: a test of your project that compares the census with the data model, written by the skill from a
  template in C# or Java. Its path goes in `census_test_file`.
- **Decisions**: read in `docs/adr` unless the settings say otherwise. The skill can propose one there; a person accepts
  it.
- **Checks**, run from the project's own copy of the scripts, `.sec-skills/scripts/`: `census-values` and
  `retention-enforced`, for CI; `census-complete`, which runs the census test alone, for local use, because CI already
  runs it with the other tests. Each exits with 0 (no findings), 1 (failed) or 2 (not run).
- **Review report**: findings with severity, rule, `path:line` and correction, exceptions, decisions needed, coverage,
  and a YAML block a script can read.
- **Survey report**: what is stored, where it goes, how long it stays and how it is protected, with no findings.

## Requirements

- A model of Sonnet class or above.
- Python 3.9 or later.
- For the census test: Entity Framework Core 8 or later with xUnit, or JPA with Hibernate 6, Spring Boot 3 and JUnit 5;
  tried on .NET 10 and on Spring Boot 3.5 with Java 21. For older versions the template has to be adapted. With another
  data layer the skill writes the same test on whatever declares the schema; without one, the list is not checked.

## Limitations

- Technical choices only: it does not say whether a project complies with a law, and picks no legal basis.
- The test sees what the data model declares. Plain SQL tables, files and caches are listed by hand; what people type
  into free text is not read.
- `retention-enforced` verifies that the code and its test are named and exist. Whether they do what they promise is for
  the review.
- An exception counts when its decision says it is accepted; the checks do not verify who accepted it. Require owners'
  review on `.sec-skills/`, the census and the decisions.
- Not for secrets, vulnerability scans or threat models (`threat-modeling`).

## Related skills

- **Pairs with**: [`access-control`](../access-control/README.md): who may call each operation, personal data included.
- **Pairs with**: [`threat-modeling`](../threat-modeling/README.md): the model this review reads first, when the project has one.
- **Pairs with**: [`resilience`](../../../ops-skills/skills/resilience/README.md), of `ops-skills`: takes the retention
  times from the census, and checks that the copies respect them.
- **Pairs with**: [`observability`](../../../ops-skills/skills/observability/README.md), of `ops-skills`: takes from the
  census which data is personal, and keeps it out of the logs.
- **Reviewer**: [`security-design-reviewer`](../../agents/security-design-reviewer.md): does the review, without the author's
  assessment.
