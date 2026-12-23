---
# Every value below is an example: replace it, or take its key away, then this line. Keep the other comments.
guide: CONTRIBUTING.md               # the document that holds the conventions
style: platform-defaults             # platform-defaults | project-style-guide: where names and layout of the code come from
style_source: PEP 8, as ruff applies it
# What a tool keeps. A convention with no entry here is kept by review.
checks:
  - id: format-and-names
    keeps: line length, order of imports, names
    tool: ruff
    config: pyproject.toml
    run_by: .github/workflows/ci.yml, job lint
    state: built                     # built: it runs in CI and fails it | planned
  - id: types
    keeps: a type on every public function
    tool: mypy
    config: pyproject.toml
    run_by: the same job
    state: planned
generated: [src/stations/schema_pb2.py]    # files that a tool writes: no convention applies to them
repositories: monorepo               # monorepo | polyrepo | hybrid
repositories_why: one team, and a decoder and its page change together
parts:
  - path: src/stations
    holds: the decoders, a library
    released: with a version of its own, by the weather team
    built_by: pytest
  - path: web
    holds: the pages
    released: with the service, on every merge
    built_by: npm test
# Code used by parts that are released apart, and how it reaches them.
shared:
  - id: decoders
    from: src/stations
    to: the archive of another team
    how: a package with a version
adr_dir: docs/adr                    # decisions; take it away when there is none
planned: []                          # keys, or paths of parts, that are not there yet
proposed: [repositories]             # keys, or ids and paths of entries, whose value nobody confirmed yet
language: en                         # of the guide, the reviews and the surveys
---

# Tailoring: codebase-conventions

How the code of this project is written and laid out. Read and written by the `codebase-conventions` skill, read by the
`project-reviewer` agent. The conventions themselves are in the guide. Nothing here is read by a script.

## Notes

What the keys cannot say. A waiver of a rule is a decision, not a note.
