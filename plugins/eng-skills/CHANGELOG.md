# Changelog

Notable changes of the eng-skills plugin. Versions follow the `version` in `.claude-plugin/plugin.json`.

## 0.14.0 - unreleased

Follows version 0.5 of the shared plugin interface contract (principles 0.5, taxonomy 0.7).

### Added

- `test-strategy`: how a project tests, on record in `.eng-skills/test-strategy.md`; the tests of a change written against
  it; a review by the new `test-reviewer` agent, with rules `TST-S1` to `TST-S9`, `TST-D1` and `TST-D2`; a survey; and
  the check `skipped-tests`, which reads C# and Java.
- `scripts/record_run.py`: the trace of a skill's own run. `test-strategy` is the first skill of the plugin to write it.
- `ddd-architect` covers the taxonomy node `domain.approach`: the strategic design document says, for each subdomain,
  whether it is built with DDD, transaction scripts or CRUD.

### Changed

- The descriptions of skills and agents are at most 600 characters, and quoted, because some were not valid YAML.

### Deprecated

- `cicd-pipelines` stays at least until 0.14. The earlier notice said it would be removed after that version: the version
  that removes it will be announced here.

## 0.13.0 - 2026-12-22

### Changed

- The plugin lives in `plugins/eng-skills/` of its repository, which now also hosts `ui-skills`, `sec-skills` and
  `ops-skills`. An installation from the marketplace needs nothing; one that points at the repository itself has to
  name the folder.
- `PRINCIPLES.md` regenerated from version 0.3.1 of the shared hub; the principles are unchanged.

### Deprecated

- `cicd-pipelines` moves to the `delivery` skill of `ops-skills`. It stays at least until 0.14, with a notice;
  the version that removes it will be announced here.

## 0.12.0 - 2026-12-10

Follows version 0.4 of the shared plugin interface contract (principles 0.5, taxonomy 0.6).

### Changed

- Tailoring files keep their values in the YAML front matter. The `adr`, `api-design`, `ddd-architect`,
  `clean-architecture` and `cicd-pipelines` skills rewrite a file of the earlier form (a fenced block, or one
  bullet per key for `cicd-pipelines`) the next time they write, keeping every value, and say so; a review only
  offers the migration.
  `adr_index.py` and `api_contract.py` read only the front matter and have a `migrate` command; a project that
  keeps a copy of `api_contract.py` replaces it with the new one after migrating.
- `cicd-pipelines` keys are now `security_policy`, `cost_context`, `required_checks`, `platforms` and
  `visibility`.
- `ddd-architect` declares the taxonomy nodes `persistence.data-access` and `persistence.concurrency` in place of
  the retired `tactical.persistence` and `tactical.concurrency`.

### Added

- Execution traces: with `HARNESS_TRACE_DIR` set to an absolute folder, the bundled scripts append one line per
  run to `eng-skills.jsonl` there (skill, script, start, duration, outcome). Without it they write nothing.
- `cicd-pipelines`: verification depth by branch role (`branches` key), and a scheduled run that verifies what
  changed since its last successful run.
- `api-design`: rule API-C5, the contract checks selected by changed paths, with the full run on the integration
  branch.
- Every skill that runs or plans checks says how it sizes them to the change and where the fuller check runs.
