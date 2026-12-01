# GitHub Actions mechanisms

Mechanisms only. Action versions are not pinned here: `<ref>` stands for the version or commit SHA the project uses.
Check details that change between releases (inputs, defaults, event payload fields) in the official documentation
at the time of use.

## Concurrency per event

```yaml
concurrency:
  group: ${{ github.workflow }}-${{ github.event.pull_request.number || github.ref }}
  cancel-in-progress: ${{ github.event_name == 'pull_request' }}
```

- `pull_request`: grouped by pull request number; a new push cancels the superseded run.
- `push` to the integration branch, `schedule`, tags: grouped by ref and never cancelled mid-publication.
- `merge_group`: each queue entry has its own ref, so entries do not cancel each other; the queue manages them.

## Diff base per event

| Event | Base | Head |
|---|---|---|
| `pull_request` | `github.event.pull_request.base.sha` | `github.event.pull_request.head.sha` |
| `merge_group` | `github.event.merge_group.base_sha` | `github.event.merge_group.head_sha` |
| `push` | run everything (`github.event.before` is all zeros for a new branch) | |

The checkout must contain both commits: `fetch-depth: 0`, or a shallow checkout plus `git fetch` of the base SHA.
A detector that cannot resolve the base runs everything.

## The `changes` job

The detector writes its outputs to `$GITHUB_OUTPUT`; scoped jobs read them in `if:`:

```yaml
changes:
  runs-on: ubuntu-latest
  outputs:
    jobs: ${{ steps.detect.outputs.jobs }}
  steps:
    - uses: actions/checkout@<ref>
      with: { fetch-depth: 0 }
    - run: python3 -m unittest discover .github/scripts
    - id: detect
      run: echo "jobs=$(python3 .github/scripts/changes.py "$BASE" "$HEAD")" >> "$GITHUB_OUTPUT"
      env:
        BASE: ${{ github.event.pull_request.base.sha || github.event.merge_group.base_sha }}
        HEAD: ${{ github.event.pull_request.head.sha || github.event.merge_group.head_sha }}
forecast-test:
  needs: changes
  if: contains(format(' {0} ', needs.changes.outputs.jobs), ' forecast-test ')
```

The padded `format` keeps one job name from matching inside another. On `push`, `BASE` and `HEAD` are empty and
the detector runs everything.

## Aggregate required check

One job is the required check. It runs whatever happened upstream, accepts `skipped` only for the path-selected
jobs, and only when `changes` succeeded:

```yaml
ci-ok:
  if: always()
  needs: [changes, lint, ingest-test, forecast-test, qa-check, dashboard-test]
  runs-on: ubuntu-latest
  steps:
    - env:
        NEEDS: ${{ toJSON(needs) }}
        PATH_SELECTED: '["ingest-test", "forecast-test", "qa-check", "dashboard-test"]'
      run: |
        jq -en --argjson needs "$NEEDS" --argjson sel "$PATH_SELECTED" '
          $needs.changes.result == "success" and
          ($needs | to_entries | all(.value.result == "success"
            or (.value.result == "skipped" and (.key as $k | $sel | index($k) != null))))'
```

`cancelled` and `failure` fail the check, and so does a skip of a job that is not path-selected (a skipped `lint`
means something upstream broke).

## No workflow-level `paths:` on a required check

`on.pull_request.paths` or `paths-ignore` on the workflow that produces a required check leaves the check pending
when the workflow does not start, and the pull request cannot merge. Select jobs inside the workflow with the
`changes` job instead. Workflow-level path filters are fine for workflows whose checks are not required.

## Permissions for path filters

Under an explicit `permissions:` block, a path-filter action that lists the pull request's files through the API needs
`pull-requests: read` on the `changes` job. A detector that diffs with git needs only `contents: read` and a deep
enough checkout.

## Cache writes from the integration branch

Branch condition for save steps and `cache-to`:

```yaml
if: github.event_name == 'push' && github.ref == format('refs/heads/{0}', github.event.repository.default_branch)
```

Use the branch name literally when the integration branch is not the default branch. Writers to cover and the
restore/save split: [cache.md](cache.md).

## Secret scan on pull requests

Scan only the pull request's commits, passing the range from the diff-base table:

- Gitleaks: `--log-opts="<base>..<head>"` on its git scan command.
- TruffleHog: `--since-commit <base>` with `--branch <head>` on its git scan.

Check the flag names against the scanner's current documentation. On `push` to the integration branch, scan the
pushed range (`github.event.before..github.sha`); keep full-history scans for a schedule.

## Merge queue

Add the `merge_group` trigger to every workflow that produces a required check, or the queue waits on a check that
never reports:

```yaml
on:
  pull_request:
  merge_group:
    types: [checks_requested]
```

The merge queue is one place for the full run that catches scope misses before the merge; the other is a full run on
`push` to the integration branch after it.
