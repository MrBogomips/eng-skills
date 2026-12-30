---
name: cicd-pipelines
description: "Designs and optimizes CI/CD pipelines (GitHub Actions first) for pull request feedback time and billed minutes. Use when setting up or designing CI/CD for a repository, when pipelines are slow or costly or use too many Actions minutes, when every job runs on every change, or when workflows are to be reviewed for efficiency. On first use it creates a per-project tailoring file, `.eng-skills/cicd-pipelines.md`. Not for diagnosing why a particular run failed, and not for a security review of application code."
---

# CI/CD pipelines

**This skill is moving** to `delivery`, in the `ops-skills` plugin, which carries this method forward. The version that
removes it from here will be announced in the changelog. Do the work with it as usual, and end the reply with one line
that tells the user so: `/plugin install ops-skills@mrbogomips` installs the new one, whose `migrate_tailoring.py` script
copies the project's `.eng-skills/cicd-pipelines.md` to `.ops-skills/delivery.md` and keeps the old file.

You already know the common techniques: one run per change, cancelling superseded pull request runs, an aggregate
required check, timeouts, versions from one source, dependency caches. Apply them as usual. This skill adds what goes
wrong without it: measuring before and after, change scoping that fails open, caches written only from the
integration branch, a secret scan limited to the pull request, the security policy the project chose, and when to
look at the pipeline again.

Priority: pull request feedback time first, billed minutes second. State every trade-off you make between them, or
against safety.

Every verification is proportionate to the change it checks, and every reduction says where the full verification
runs instead: on the integration branch after the merge, in the merge queue, in the scheduled run or before a
promotion. The efficiency patterns this skill applies are cited by ID: EFF-1 selection by blast radius (section 5),
EFF-2 verification by branch role and EFF-3 incremental scheduled run (section 6), EFF-4 repetitive work in scripts
(the metrics script and the change detector), EFF-5 recorded scope miss (sections 2 and 5), EFF-6 measured
optimization (sections 2 and 8).

Paths to the skill's own files are relative to this skill's folder; every other path is relative to the target
project's root, where the script runs. Mechanisms per platform:
[references/github-actions.md](references/github-actions.md). For another platform, apply the same rules and check
its mechanisms in its official documentation.

First, run `python3 "${CLAUDE_SKILL_DIR}/../../scripts/record_run.py" start --skill cicd-pipelines`. If it prints a
time, call the same script before the final reply, for whatever reason: `end --skill cicd-pipelines --started <that
time> --outcome <outcome> --mode <mode>`. The outcome is `ok` when the work was done, findings or not, `failed` when an
error stopped it, `not_run` when it could not start. If it prints nothing, there is no run to record. The mode is
`design` when workflows are written or changed, `review` when they are only read.

## 1. Tailoring

Read the project's tailoring file: `.eng-skills/cicd-pipelines.md`, or the path its `AGENTS.md` / `CLAUDE.md` gives.
If there is none, create `.eng-skills/cicd-pipelines.md` from [assets/cicd-pipelines.md](assets/cicd-pipelines.md),
filling every value the repository shows, and tell the user it was created. The file is committed with the
project. For the keys the repository cannot tell (security policy, cost context, required checks it cannot read,
branch roles), ask the user once, in one question. Write only keys whose value is known; leave the others out,
never a `{...}` placeholder. Keys, sources and meaning:
[references/configuration.md](references/configuration.md).

The keys live in the file's YAML front matter; keep the keys you do not know. A file in the earlier form (one
`- Key: value` bullet per key in the body) is rewritten into the front matter when the skill writes the pipeline,
every value and note kept, as configuration.md says, and the user is told. A review that changes no workflow reads
the earlier form as it is and offers the migration at the end.

- **`security_policy`** (`enforce` | `report` | `ignore`): if none is recorded, it is part of that question, with
  the offer to record the answer. With no answer, use `report` and say so, without writing it to the file.
- **`visibility`**: ask `gh repo view --json visibility` first; fall back to the key; otherwise say it is unknown.
- **Integration branch**: the branch pull requests target, from the repository (default branch, branch rules).

## 2. Measure first

When the repository has run history, measure before designing:

```sh
python3 "${CLAUDE_SKILL_DIR}/scripts/ci_metrics.py" --repo OWNER/NAME --base <integration branch> \
  --record <session scratchpad>/ci-before --format md
```

- Keep the Markdown report: put it in the proposal and in the pull request description or commit message of the
  change. It is the "before" that section 8 compares against; the recording lives only in this session, and the old
  runs cannot be fetched again once newer ones push them past `--limit`.
- Leave `--branch` out: it filters out the pull request branches, and with them the "Skipped in PR, failed after
  merge" finding. Add `--workflow` only to narrow a repository with many unrelated workflows.
- Exit 1 prints one reason (no `gh`, no authentication, no runs). Then read the workflows statically and say in the
  proposal that the design rests on heuristics and that the expected gains are estimates.
- Reading the output: job p50/p95 and billable minutes show where pull request time and money go; a high queue p95
  is runner capacity, not YAML; duplicate runs mean a push and a pull request trigger fire for the same commit.
- Each "Skipped in PR, failed after merge" hit is a candidate to triage, not a confirmed scope miss: jobs skipped on
  pull requests by a branch condition (deploy only from the integration branch) show up too. A job that was skipped
  by change scoping and then failed is a scope miss: fix the map and add a detector test case for the path.

## 3. Propose the design before the YAML

Before writing any workflow, give a design proposal:

- **Scope → jobs map**: which changes run which jobs, or "every change runs everything" when no scoping is needed.
- **Depth per branch** (section 6): what runs on pull requests, after the merge, in the scheduled run and before a
  promotion.
- **Trade-offs**: each one, with what it costs (time, minutes, coverage, maintenance).
- **Expected gain**: per job from the measured p50 and billable minutes, or marked as an estimate.
- **Security findings** per section 7, and the public-repository flag.

Wait for approval, then write the YAML. Edit directly only for a fix confined to one file. When the user cannot be
asked (a non-interactive run, or no way to put a question to the user in this session), put the proposal in the
reply and write the YAML after it, marking each open choice `Assumption:` with the alternative you did not take.

## 4. Caches: read everywhere, write only from the integration branch

Every cache is restored on every run and saved only by runs on the integration branch. Inventory every step that can
write a cache, not only the explicit cache steps: the built-in caches of setup actions (some save by default),
Docker `cache-to`, third-party actions with their own cache. Mechanisms and trade-offs:
[references/cache.md](references/cache.md).

## 5. Change scoping, only when the repository needs it (EFF-1)

Scope jobs to the changed paths only when both hold:

- the repository has several areas that build and test independently (services, packages, apps);
- pull request time or minutes go mostly to jobs unrelated to a typical change (from the metrics, or from the job
  list when there are none).

A single service, or a repository where every job is short, gets no change detector and no path map: say so in the
proposal and stop at the techniques above. Otherwise follow [references/change-scope.md](references/change-scope.md):
it covers the build tool's affected graph, the inventory of what each job reads, failing open on unknown paths, and
the full run after merge.

## 6. Depth by branch role and the scheduled run (EFF-2, EFF-3)

Read the `branches` key. With none, the integration branch is `development` with `full` verification.

- **Promotion** to `pre-production` or `production`: the fullest verification, every job, blocking the promotion.
  Never reduced, whatever the tailoring says.
- **`development` with `light`**: pull requests run what their change scope selects (section 5, or everything when
  there is no scoping) minus the slow suites the team names (end-to-end, long integration); the slow suites run in
  the scheduled run. Say in the proposal which suites wait and how long a defect can stay unseen (until the next
  scheduled run).
- **`acceptance`**: the team chooses the depth; advise `full` when people outside the team test there.
- **Scheduled run** (whenever a branch is `light`, or a full-history job such as a secret scan moves off pull
  requests): it verifies what changed since its last successful run, not the whole repository. Take the commit of
  the last successful scheduled run (`gh run list --workflow <file> --event schedule --status success --limit 1
  --json headSha`), compute the change scope from it with the same detector as pull requests, and run everything when
  there is no earlier successful run, the commit is no longer reachable or the diff cannot be computed.
- **Escapes**: a defect the scheduled run or a promotion finds after a light verification let it through is a scope
  miss: record it, fix the selection and add a detector test for the case (EFF-5).

## 7. Secret scan and security audit

- **Secret scan**: on pull requests, scan only the commits of the pull request, not the whole history.
- **Audit**: run the checks in [references/security-audit.md](references/security-audit.md) and act on each finding
  as the policy says: `enforce` fixes it in the design, `report` lists it in the proposal and leaves the workflow as
  it is, `ignore` skips the audit.
- **Under `ignore`**: keep the existing hardening (pins, permissions), and write least-privilege defaults into any
  YAML written from scratch, as under every policy.
- **Public repository**: whatever the policy, flag it to the human in the proposal, with the findings that matter
  more because of it (fork pull requests, `pull_request_target`).

## 8. Measure after, with the same method (EFF-6)

Once the new pipeline has as many runs as the first measure covered, run the script again with the same
options (`--base`, `--workflow`, `--limit`) into `<session scratchpad>/ci-after`, and report before and after side by
side. The "before" is the report kept in section 2 (the proposal, the pull request or the commit message); replay it
with `--input <session scratchpad>/ci-before` only when that recording still exists. If too few runs exist yet, say
so and give the exact command for later. Never compare a measured "before" with an estimated "after" without saying
which is which.

## 9. When to look again

End the reply with the commit the review was based on (`git rev-parse HEAD`) and the conditions that call for a new
review, each checkable from that commit:

- workflow or detector files changed since: `git log --oneline <sha>..HEAD -- .github/`;
- new project manifests or top-level folders (not every added file): `git diff --name-only --diff-filter=A
  <sha>..HEAD`, read for manifests and new first path segments;
- lockfile churn (cache keys and install times move): `git log --oneline <sha>..HEAD -- <lockfiles>`;
- merged pull requests since the review at least as many as the runs the measure read (`--limit`), enough to measure
  again: `gh pr list --state merged --base <integration branch> --search "merged:>=<review date>" --limit <n>`
  (squash merges leave no merge commit to count with `git log`).

## Common mistakes

| Mistake | Instead |
|---|---|
| A path map that lists known areas and lets anything else run nothing | Unknown paths run everything; test a new top-level folder |
| Dropping a setup action's `cache:` line and calling the cache disabled | Check the action's default: some cache unless told not to |
| `--branch main` on the metrics script | No `--branch`, or the pull request runs disappear from the scope-miss finding |
| Treating every scope-miss hit as a bug | Triage: branch-gated jobs are skipped on pull requests by design |
| A change detector on a single-service repository | No detector; the section 5 test says when one pays |
| A nightly run that tests the whole repository every night | Verify what changed since the last successful scheduled run; everything only without one |
| Lighter checks before a promotion to production | Promotions get the fullest, blocking verification, whatever the tailoring says |
| YAML first, rationale after | Proposal first; in a non-interactive run, proposal then YAML with assumptions |
