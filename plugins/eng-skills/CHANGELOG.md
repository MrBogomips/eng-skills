# Changelog

Notable changes of the eng-skills plugin. Versions follow the `version` in `.claude-plugin/plugin.json`.

## 0.15.4 - 2027-01-01

### Changed

- The agents no longer fix their model: each runs on the one your session uses, or on the one you set for subagents. It
  was Sonnet for the reviewers, Opus for `adr-reviewer`. To go back, set `CLAUDE_CODE_SUBAGENT_MODEL`.
- `documentation-reviewer` works at high effort, as the other reviewers do.
- The color of an agent says what it can do: blue only reads files, yellow also runs commands, green also writes files.

## 0.15.3 - 2026-12-30

### Changed

- Every skill that creates a settings file says that the file is committed with the project, in its instructions and in
  its README.

## 0.15.2 - 2026-12-30

### Changed

- `safe-migration` says that how a copy is made and restored is for `resilience`, of `ops-skills`, when it is installed.
- `integration-design` leaves the time limits and retries of a call to `resilience`, when it is installed.
- `project-reviewer` names the default path of the settings file it reads, `.eng-skills/<skill>.md`.

## 0.15.1 - 2026-12-30

### Changed

- `cicd-pipelines` says what really happens to its settings when you move to `delivery`, of `ops-skills`: they are copied,
  and the old file stays. The version that removes the skill will be announced here.
- `codebase-conventions` sends the jobs of CI to `delivery` too, not only to `cicd-pipelines`.
- The READMEs share one order of sections, with use cases, settings, related skills and the agent that reviews. The
  plugin's README has a table of what each skill requires, and says when each settings file is created.

## 0.15.0 - 2026-12-25

Follows version 0.5 of the shared plugin interface contract (principles 0.5, taxonomy 0.7), with no open deviation.

### Added

- `integration-design`: how the parts of a system exchange data, on record in `.eng-skills/integration-design.md`, one
  entry for each exchange and each job; a review with rules `INT-E1` to `INT-E7`, `INT-J1`, `INT-J2` and `INT-R1`; a survey. It
  covers the taxonomy nodes `architecture.communication`, `architecture.consistency`, `integration.messaging` and
  `integration.scheduling`.
- `persistence-design`: how a system stores its data, on record in `.eng-skills/persistence-design.md`; a review with rules
  `PER-D1` to `PER-D6`, `PER-O1` to `PER-O3`, `PER-T1` to `PER-T3`, `PER-R1`, `PER-R2` and `PER-K1`; a survey. It covers the
  taxonomy nodes `persistence.database`, `persistence.orm`, `architecture.tenancy` and `operations.reporting`.
- `safe-migration`: what others use is changed or removed with a plan, one file for each change, that names its users, the
  way back of each phase, the owner and the date of the removal; the check `planned-removals` (`change_plans.py`) on SQL
  and EF Core migrations; a review with rules `MIG-P1` to `MIG-P7` and `MIG-K1`; a survey. It covers the taxonomy node
  `architecture.evolution`.
- `codebase-conventions`: the conventions of a codebase in one guide, each with the place to copy from and what keeps it,
  and a record of the tools that check them, of one repository or several and of the folder of each part; a review with
  rules `CON-G1`, `CON-G2`, `CON-C1`, `CON-N1`, `CON-N2`, `CON-L1` and `CON-K1`; a survey. It covers the taxonomy nodes
  `code.conventions` and `architecture.repo-layout`.
- `legacy-modernization`: existing code without tests changed in three steps, each with its commit: tests of what it does
  today, the structure, the new behavior; a plan for a service, with an end for each step; a review with rules `LEG-S1` to
  `LEG-S3` and `LEG-P1` to `LEG-P3`.
- `api-design` covers the messages a service sends: examples in `messages_path`, rules `API-M1` to `API-M4`, the check
  `message-contract` (`api_contract.py messages`), a table in the survey. The key `client_types` says where a frontend's
  types come from, and the taxonomy node `frontend.api-contract` is covered. A project replaces its copy of the script to
  get the new check.
- `project-reviewer`: a read-only agent that reviews against the rule catalog of the skill that sends it.

### Changed

- `technical-writing` and `docs-impact` keep their settings in files of their own, `.eng-skills/technical-writing.md` and
  `.eng-skills/docs-impact.md`. The first time each one writes, it copies there its values from the `## Documentation` section
  of `CLAUDE.md` or `AGENTS.md`, and leaves the section as it is: remove it once both files exist, or as soon as
  `technical-writing` has its own when no line in it is for `docs-impact`.
- The criteria of `adr` say where each one applies, which settings change it and how it is verified, in the same columns
  as the other catalogs. Identifiers and severities are the same.
- `test-strategy` does not report the tests of today's behavior that the record of `legacy-modernization` names under
  `TST-S1`, `TST-S4` and `TST-S8`.
- `adr`, `api-design`, `cicd-pipelines`, `technical-writing` and `docs-impact` also record their own run where
  `HARNESS_TRACE_DIR` points. No deviation from the contract is left in `filierai.yml`.

## 0.14.0 - 2026-12-23

Follows version 0.5 of the shared plugin interface contract (principles 0.5, taxonomy 0.7).

### Added

- `test-strategy`: how a project tests, on record in `.eng-skills/test-strategy.md`; the tests of a change written against
  it; a review by the new `test-reviewer` agent, with rules `TST-S1` to `TST-S9`, `TST-D1` and `TST-D2`; a survey; and
  the check `skipped-tests`, which reads C# and Java.
- `design-simplifier`: challenges a design before it is built, through the new `simplicity-reviewer` agent, with rules
  `SIM-F1`, `SIM-P1` to `SIM-P3`, `SIM-S1` and `SIM-A1` to `SIM-A3`, and shows for each requirement what meets it after
  the cuts. Asked to simplify, it applies them to the design. Its settings file is optional.
- `domain-kb-write`: a domain knowledge base in `docs/domain/`, one Markdown file for each entry, in the form of
  capability C10 of the contract. It covers the taxonomy node `domain.language`.
- `domain-kb-read`: answers questions from that base, and compares it with the code in a fixed report.
- With `HARNESS_TRACE_DIR` set, `test-strategy` also records each run of the skill: mode, duration and outcome.
- `ddd-architect` covers the taxonomy node `domain.approach`: the strategic design document says, for each subdomain,
  whether it is built with DDD, transaction scripts or CRUD.

### Changed

- The descriptions of skills and agents are at most 600 characters, and quoted, because some were not valid YAML.

### Deprecated

- `cicd-pipelines` stays at least through 0.14. This replaces the notice of 0.13.0, which announced its removal after
  0.14: the version that removes it will be announced here.

## 0.13.0 - 2026-12-22

### Changed

- The plugin lives in `plugins/eng-skills/` of its repository, which now also hosts `ui-skills`, `sec-skills` and
  `ops-skills`. An installation from the marketplace needs nothing; one that points at the repository itself has to
  name the folder.
- `PRINCIPLES.md` regenerated from version 0.3.1 of the shared hub; the principles are unchanged.

### Deprecated

- `cicd-pipelines` moves to the `delivery` skill of `ops-skills`. It stays in 0.13 and 0.14, with a notice, and is
  then removed.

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
