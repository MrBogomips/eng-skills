---
summary: Keeps a census of the personal data a service stores - class, purpose and retention per field - checked in CI against the data model, and reviews or surveys what is logged, sent, kept and deleted.
---

# data-protection

Every field a service stores is in a committed census: personal ones with a class, a purpose and a retention time, the
others listed as not personal. A test compares the census with the data model, so a new field cannot go in unseen. The
skill also reviews how personal data is handled against seven rules with fixed severities, and surveys an existing
service without judging it.

## Why

A capable model finds the personal data of a service when asked, copies and hidden columns included. What changes each
time is everything else: where the list is, its shape, the scale of sensitivity, a checker written anew, the sections of
a review. Asked only what is stored, it starts proposing fixes. The skill fixes those choices, ships the test, and ties
each retention time to the code that enforces it, which is where notices and code most often disagree.

## Usage

Ask in your own words; Claude Code picks the skill:

```text
list the personal data we store and make CI complain when someone adds a field without saying what it is
review how this service handles personal data before we release it
which personal data does this service store, and where does it go?
```

Classes and retention times are your choice: the skill proposes them and says which ones it proposed.

## Inputs and outputs

- **Settings**: `.sec-skills/data-protection.md`: classes and what each one asks for, named retention times with the
  code that enforces them, accepted exceptions.
- **Census**: one line per stored field, plus who receives personal data and which fields.
- **Census test**: a test of your project, in C# or Java, that compares the census with the data model.
- **Checks**, run from the project's own copy of the scripts: `census-values`, `census-complete` and
  `retention-enforced`. `census-complete` builds the project and runs its test. Each exits with 0 (no findings), 1
  (failed) or 2 (not run).
- **Review report**: findings with severity, rule, `path:line` and correction, exceptions, decisions needed, coverage,
  and a YAML block a script can read.
- **Survey report**: what is stored, where it goes, how long it stays and how it is protected, with no findings.

## Requirements

- A model of Sonnet class or above.
- Python 3.9 or later.
- For the census test: Entity Framework Core, or JPA with Spring Boot. With another data layer the skill writes the same
  test on whatever declares the schema.

## Limitations

- Technical choices only: it does not say whether a project complies with a law, and picks no legal basis.
- The test sees what the data model declares. Plain SQL tables, files and caches are listed by hand; what people type
  into free text is not read.
- `retention-enforced` verifies that the code and its test are named and exist. Whether they do what they promise is for
  the review.
- An exception counts when its decision says it is accepted; the checks do not verify who accepted it. Require owners'
  review on `.sec-skills/`, the census and the decisions.
- Not for who may call an operation, secrets, vulnerability scans or threat models.
