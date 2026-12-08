# Contract checks in CI

Identifier: `contract-checks-ci` · Rules: API-C1, API-C2, API-S2, API-S3

Applies to: the CI pipeline of every repository that holds a contract file.

**Contract**
- The checks of [../checks.md](../checks.md) run on every pull request that can change the contract, from the
  project's own copy of `api_contract.py`, with no plugin installed.
- A not-run check fails the job, with its reason on the first line: a missing tool or base ref is never a
  silent pass.
- The comparison runs against the integration branch the pull request targets, fetched in the job.

**Minimal shape: GitHub Actions**

    contract:
      runs-on: ubuntu-latest
      steps:
        - uses: actions/checkout@<pinned sha>
          with: { fetch-depth: 0 }
        - uses: actions/setup-dotnet@<pinned sha>
          with: { global-json-file: global.json }
        - uses: actions/setup-go@<pinned sha>
          with: { go-version: stable }
        - run: go install github.com/oasdiff/oasdiff@v1.42.0
        - run: python3 .eng-skills/api-design/api_contract.py drift
        - run: python3 .eng-skills/api-design/api_contract.py --base "origin/${{ github.base_ref || 'main' }}" compat
        - run: python3 .eng-skills/api-design/api_contract.py errors

**Local choices**
- Its own job, or steps in the build job that already restores and builds the API.
- How `oasdiff` is installed (Go, release binary, container), pinned to one version.
- `base_ref` for pull requests that target another branch than the default (`origin/${{ github.base_ref }}`).
