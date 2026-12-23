# Contract checks in CI

Identifier: `contract-checks-ci` · Rules: API-C1, API-C2, API-C5, API-M1, API-M2, API-S2, API-S3

Applies to: the CI pipeline of every repository that holds a contract file or examples of messages.

**Contract**
- The checks of [../checks.md](../checks.md) run on every pull request that can change the contract, from the project's
  own copy of `api_contract.py`, with no plugin installed. When the pipeline selects jobs by changed paths, the
  selection for these checks covers the sources the generator reads, the contract file, the folder of the message
  examples, the tailoring, the script and the pipeline file; an unknown path or a failed diff runs them, and every push
  to the integration branch runs them in full (API-C5, EFF-1).
- A not-run check fails the job, with its reason on the first line: a missing tool or base ref is never a
  silent pass.
- The comparison runs against the integration branch the pull request targets, fetched in the job.

**Minimal shape**

The job around them (checkout with the full history, the SDK, `oasdiff` pinned to one release) is routine; the steps are
not:

    python3 .eng-skills/api-design/api_contract.py drift
    python3 .eng-skills/api-design/api_contract.py --base "origin/${{ github.base_ref || 'main' }}" compat
    python3 .eng-skills/api-design/api_contract.py errors
    python3 .eng-skills/api-design/api_contract.py --base "$BASE" messages

The last step compares with what was published before, so it runs only where there is a before: on pull requests, with
`BASE: origin/${{ github.base_ref }}`; on pushes to the integration branch, with `BASE: ${{ github.event.before }}`; in
a merge queue, with `BASE: ${{ github.event.merge_group.base_sha }}`. An `if:` leaves it out of manual and scheduled
runs.

With the tailoring at another path, each command gets `--config <path>`. Leave out the steps of a part the project does
not have. Run the others even when one fails, so the job reports every outcome.

**Local choices**
- Its own job, or steps in the build job that already restores and builds the API.
- How `oasdiff` is installed (Go, release binary, container), pinned to one version.
- `base_ref` for pull requests that target another branch than the default (`origin/${{ github.base_ref }}`).
