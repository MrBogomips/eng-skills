# Changelog

## 0.3.0

- New skill `access-control`: a permission declared on every operation, a generated inventory of operations,
  permissions and roles, a refusal test per permission, one layer for data rules. Eight rules (SEC-A1 to SEC-A8), four
  checks and a survey, on ASP.NET Core and Spring sources.
- New skill `data-protection`: a census of the stored fields with class, purpose and retention, a test that compares it
  with the Entity Framework Core or JPA model, retention times tied to the code that enforces them. Seven rules (SEC-D1
  to SEC-D7), three checks and a survey.
- New skill `threat-modeling`: one file with boundaries, threats, invariants, accepted risks and the findings reviewers
  report or leave out; text an agent reads counts as outside data. An open threat is named first and fails no check.
  Four rules (SEC-T1 to SEC-T4), two checks, of which one fails when a way in appears or changes, and a survey.
- `supply-chain` reads Maven and Gradle projects too: dependencies, plugins, version catalogs, repositories and
  wrappers. A Gradle declaration it cannot read is a finding, not a gap. `pinning` can differ by ecosystem.
- `supply-chain`: new rule SEC-S6 and check `known-vulnerabilities`, which runs the tool the project chose and repeats
  its SARIF report. A tool that is missing, fails, or reports nothing without ever having been seen to report, is
  `not run`.
- `supply-chain`, for .NET: `packages.config`, the shared MSBuild files and the content of the lock file are read; the
  decision of an added source must exist and be accepted, in the new `decisions_dir`; an accepted decision can waive a
  finding; tools and MSBuild SDKs no longer need brackets. The texts of SEC-S4 and SEC-S5 cover the three ecosystems.
- `supply-chain`: reports leave out the user, the password and the tokens written in an address or in the credentials of
  a repository.
- `supply-chain`: its scripts are now several files and share `sec_common.py` with the other skills. A project with the
  single script of 0.2 gets a proposal to update. The survey names the ecosystem of each row, and the skill records its
  own run.
- `supply-chain`, updating a project from 0.2: let the skill copy all the scripts again; set `decisions_dir` if a source
  has `origin: added`; declare the sources of the Maven or Gradle builds the repository also holds; have git in CI.
- New agent `security-design-reviewer`: a read-only review against the catalog of the skill it is given. It reads the
  project's threat model first, when there is one.
- `access-control`, `threat-modeling` and `supply-chain` take the project's files from git, whatever their folder is
  called, read them in the encoding their first bytes declare, and stop at a symbolic link to source they do not read.
  `access-control` leaves hidden folders out.
- Follows contract 0.5 and taxonomy 0.7 of `filierai-hub` 0.4.0; `PRINCIPLES.md` regenerated.

## 0.2.1

- The plugin lives in `plugins/sec-skills/` of the `MrBogomips/eng-skills` repository, with its history. The skills are
  unchanged.
- `PRINCIPLES.md` regenerated from `filierai-hub` 0.3.1; the principles are unchanged.

## 0.2.0

- Follows contract 0.4, principles 0.5 and taxonomy 0.6 of `filierai-hub` 0.3.0; `PRINCIPLES.md` regenerated.
- `supply-chain`: `select --since <ref>` reads the diff and says which checks a change needs (EFF-1, EFF-4); the
  full run moves to a scheduled job and the integration branch. The rules cite the patterns they realize.
- `supply-chain`: the script appends an execution trace per run to `$HARNESS_TRACE_DIR/sec-skills.jsonl` when the
  variable is set (C9). The skill's own run writes no event yet: declared as a known deviation.
- `supply-chain`: the tailoring is read only from its YAML front matter; a file in an earlier form is rewritten,
  keeping every value, and keys the skill does not know are kept.
- Script version 0.3.0: projects with an older copy in `.sec-skills/scripts/` are offered the update.
- CI runs the hub conformance checks of 0.3.0 and checks the traces the script writes.

## 0.1.0

- `supply-chain`: survey of a .NET project's direct dependencies and checks SEC-S1 to SEC-S5.
