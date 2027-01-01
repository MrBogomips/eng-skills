# Changelog

All notable changes to this plugin. Versions follow semantic versioning; in 0.x a minor version may be incompatible.

## 0.4.4

- `delivery-reviewer` no longer fixes its model, which was Sonnet: it runs on the one your session uses, or on the one
  you set for subagents with `CLAUDE_CODE_SUBAGENT_MODEL`.
- The agent is yellow in Claude Code: it reads files and runs commands.
- The check scripts change only in the version they carry: an older copy in a project gives the same results.

## 0.4.3

- Every skill says that its settings file is committed with the project, in its instructions and in its README.
- The check scripts change only in the version they carry: an older copy in a project gives the same results.

## 0.4.2

- `resilience` names `safe-migration`, of `eng-skills`, for a change to data that others still use, and
  `data-protection`, of `sec-skills`, for which data is personal and how long it may be kept.
- `environments` and `observability` no longer say that `sec-skills` defines what a secret is: that comes from the
  project's data classification.
- The description of `observability` says that a review does not create its settings file.
- The check scripts change only in the version they carry: an older copy in a project gives the same results.

## 0.4.1

- `delivery`: its guide to the settings says that a design or a decision on branches creates the file; a review does not,
  and a survey may only propose it.
- The READMEs share one order of sections, with settings, related skills and the agent that reviews.
- The check scripts only report version 0.4.1 in their traces: you need not copy them again.

## 0.4.0

Interface contract 0.5 (principles 0.5, taxonomy 0.7), checked against `filierai-hub` v0.4.0.

### release-rollout

- New skill: how a version reaches its users, the signals that stop it, the way back and when it was last tried, and the
  project's feature flags with owner and end date. Rules `OPS-L1` to `OPS-L9`, three executable checks (`flags`,
  `expired`, `release`), a survey, and tailoring in `.ops-skills/release-rollout.md`. It prepares releases and never
  runs one.
- Known limits of `flags`: a call it cannot follow to a name is a notice, and then a flag that nothing seems to read is a
  notice too; a JSON register that gives a flag twice keeps the last one.
- `delivery-reviewer` reviews this subject too, under the scope `release-rollout`. In every scope it opens the decision
  behind a waiver, and keeps a finding when the project itself lacks what a draft leaves out.

### incident-readiness

- New skill: a runbook for every alarm that wakes a person, the date of its last trial, a severity scale, a tried way
  for the page to arrive, and blameless analyses whose actions have owner and date. Rules `OPS-I1` to `OPS-I10`, three
  executable checks (`runbooks`, `actions`, `due`), a survey, and tailoring in `.ops-skills/incident-readiness.md`. It
  does not handle an incident in progress.
- Known limits of the checks: alarms with the same name share one entry of `known`, and a YAML document that is a bare
  list is skipped with no notice.
- `delivery-reviewer` reviews this subject too, under the scope `incident-readiness`.

### performance-engineering

- New skill: objectives with percentile, limit, load and environment, one script that measures and tells a slowdown from
  noise, and changes made one at a time on evidence. Rules `OPS-P1` to `OPS-P8`, three executable checks (`objectives`,
  `limits`, `compare`) and the command `measure`, a survey, and tailoring in `.ops-skills/performance-engineering.md`. It
  never puts load on a live system.
- Known limits of `measure`: it sends GET requests with no sign-in, and cannot tell that a local address leads to another
  machine. `limits` and `compare` need five runs.
- `delivery-reviewer` reviews this subject too, under the scope `performance-engineering`.

## 0.3.0

Interface contract 0.5 (principles 0.5, taxonomy 0.7), checked against `filierai-hub` v0.4.0.

### observability

- New skill: log contract, correlation across services and queues, metrics, service objectives with error budgets and
  alerts. Rules `OPS-O1` to `OPS-O10`, three executable checks (`log-source`, `log-trail`, `objectives`), a survey, and
  tailoring in `.ops-skills/observability.md`. `log-source` reads C# and Java; `log-trail` and `objectives`
  work with any language.
- Known limits of the checks: when two literals of one argument hold the same placeholder in the branches of a
  condition, the second is matched with the wrong value and can be a false finding; with `address` in `sensitive`,
  technical fields such as `server.address` are findings too: write `email_address` or `home_address`. A
  chain of log calls whose type argument is a tuple, or that starts from a static class such as `LogManager`, gives a
  notice, not a finding.

### environments

- New skill: environments, configuration and secrets, hosting, infrastructure as code, deployment units, broker and
  gateway, with the monthly cost as a criterion. Rules `OPS-E1` to `OPS-E10`, two executable checks (`settings`,
  `choices`), a survey, and tailoring in `.ops-skills/environments.md`. `settings` reads C# and Java.
- Known limit of `settings`: a setting that two services read from the same shared file counts once for each, so a
  `known` entry must name its `service`. In an address, `$name` in lower case is read as a password, not as a variable:
  write `${name}`.

### resilience

- New skill: time limits, retries, what users get when a dependency fails, backups with a tried restore, and how long
  data is kept. Rules `OPS-R1` to `OPS-R12`, two executable checks (`dependencies`, `data`), a survey, and tailoring in
  `.ops-skills/resilience.md`. `dependencies` reads C# and Java.

### delivery

- Branches, protection and approval: `branching` and `branches[].protection` in the tailoring, rules `OPS-D16` to
  `OPS-D18`, more findings from `delivery-map` and `gate-guard` when they are declared, and the check
  `branch-protection`, which compares them with what GitHub enforces. A branch can have the role `maintenance`.
- Attacks on workflows: rules `OPS-D19` to `OPS-D23`, a wider `OPS-D10`, and the check `workflow-attacks`, which runs
  the public scanner `zizmor` when it is installed.
- The survey has a section on protection and approval, and can answer a question about one part.
- On a branch verified in `full`, a change to documentation alone runs only the documentation's checks. `OPS-D13` also
  covers `maintenance` branches. A branch that integrates and deploys can stay `scoped` when the deployment waits for
  the full run.
- A review can be limited to the security rules, and applies them whatever `security_policy` says.
- Repositories whose build tool knows the graph of its projects: pull requests select the affected projects with the
  tool's own command. Its cache of task results does not replace the selection.
- `migrate_tailoring.py` now carries over the keys of a `.eng-skills/cicd-pipelines.md` that holds them in front matter.
  Earlier versions dropped them all and reported success. **If you migrated such a file**, copy its keys into
  `.ops-skills/delivery.md` by hand, or move that file away and migrate again.
- **To do on upgrade**: replace the copy of `delivery_gates.py` in `.github/scripts/`. A tailoring without `branching`
  passes as before. `gate-guard` now also fails a change that loosens a declared `protection` together with other code.
  To use `branch-protection`, add the scheduled workflow in `references/checks.md`.

### Reviewer and traces

- `delivery-reviewer` also reviews logs, correlation, metrics and objectives, environments, settings and platform
  choices, and how a system copes with failures: the caller names the scope. Its description was not valid YAML, and is
  now shorter.
- `scripts/record_run.py` writes the execution trace of a skill's own run. All the skills use it.

## 0.2.1

- The plugin lives in `plugins/ops-skills/` of the `MrBogomips/eng-skills` repository, with its history. The skills are
  unchanged.
- `PRINCIPLES.md` regenerated from `filierai-hub` 0.3.1; the principles are unchanged.

## 0.2.0

Interface contract 0.4 (principles 0.5, taxonomy 0.6), checked against `filierai-hub` v0.3.0.

### delivery

- Verification sized to the change, with the full verification moved, never dropped. The rule catalog gains a
  *Patterns* field citing the shared efficiency patterns each rule realizes.
- OPS-D6 rewritten: the depth of verification follows the branch role declared in the new tailoring key `branches`
  (`full`, `scoped`, or `light` with `deferred` jobs), and what a reduced verification left out runs later.
  `safety_net` gains `scheduled-run`.
- OPS-D3: a scheduled run diffs against its last successful run instead of running everything.
- OPS-D4: the aggregate check also accepts the skips of declared deferred jobs.
- New rules: OPS-D13 (a promotion to pre-production or production runs every job and blocks), OPS-D14
  (documentation-only changes run only the documentation's checks, a single service included), OPS-D15 (the
  scheduled run verifies what changed since its last successful run).
- The `delivery-map` check validates the declared branches and their deferred jobs.
- `ci_metrics.py` reports the repository's Actions caches by the ref that saved them; recordings gain
  `caches.json`, and older recordings still replay.
- Execution traces: with `HARNESS_TRACE_DIR` set, `ci_metrics.py`, `migrate_tailoring.py` and `delivery_gates.py`
  append one event per run to `ops-skills.jsonl`. The skill's own run writes no event yet (declared as a known
  deviation).
- `migrate_tailoring.py` keeps keys it does not know and reads values wrapped over several lines.
- Tailoring files with their keys outside the front matter are rewritten into it, keeping every value.

## 0.1.0

- `delivery` skill with the `delivery-reviewer` agent, gate checks and run metrics; interface contract 0.3.
