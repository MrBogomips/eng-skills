---
# Every value below is an example: replace it, or take its key away. Keep the comments.
#
# levels: the test levels the project has, from the closest to the code outwards. proves: what only this level can show.
# runs: where it runs, `change` for every change or `main` for the integration branch or a schedule.
shape: pyramid                       # pyramid | trophy | honeycomb: where most of the tests are
levels:
  - {name: domain, path: tests/Seeds.Domain.Tests, proves: rules and calculations, runs: change}
  - {name: handlers, path: tests/Seeds.Api.Tests, proves: queries and constraints, runs: change}
# What a unit test isolates: one class, or one behavior with the classes it needs.
unit: behavior-as-unit               # behavior-as-unit | class-as-unit
# What is never replaced, with its version in production, and what is replaced by a double. Whatever is in neither list
# is real. except: where the thing itself is under test.
real: [mysql 8.4]
replaced:
  - {what: label printer, why: it prints}
  - {what: queue, why: slow to start, except: the tests of its client}
integration: real-dependencies-in-containers   # real-dependencies-in-containers | in-memory-substitutes | shared-environment
# How a test stays apart from the others on a shared dependency.
isolation: own-data                  # own-data | transaction-rollback | truncate | database-per-class
clock: a fixed clock passed in       # how a test decides the time; none when no rule depends on it
end_to_end: none                     # critical-flows-in-ci | critical-flows-in-staging | none
flows: []                            # the critical flows, when end_to_end is not none
test_data: builders                  # builders | fixtures | anonymized-copies
test_data_path: tests/Seeds.Domain.Tests/Build.cs
# Rules that must hold for any input, such as totals that add up, or none.
property_tests: {where: [src/Seeds.Domain/FineSplit.cs], tool: CsCheck}
# Whether tests notice a change in the code: a tool on the changed files of these folders, or none.
mutation_tests: none                 # {where: [src/Seeds.Domain], tool: Stryker.NET, runs: main} | none
tools: [xunit, testcontainers]
guide: docs/testing.md               # the document for people: which test for which change, and one to copy
adr_dir: docs/adr                    # decisions; take it away when there is none
proposed: []                         # keys whose value nobody confirmed yet
language: en                         # of the documents this skill writes
---

# Tailoring: test-strategy

How this project tests. Read and written by the `test-strategy` skill, read by the `test-reviewer` agent. Nothing below
the front matter is read by a script.

## Notes

The reasons the keys cannot say, such as why there are no end-to-end tests. A waiver of a rule is a decision, not a note.
