---
checks:
  - id: contract-drift
    run: "python3 .eng-skills/api-design/api_contract.py drift"
    rules: [API-C1]
  - id: contract-compat
    run: "python3 .eng-skills/api-design/api_contract.py compat"
    rules: [API-C2]
  - id: error-format
    run: "python3 .eng-skills/api-design/api_contract.py errors"
    rules: [API-S2, API-S3]
---

# Checks of api-design

The project runs these checks in its own CI, with no plugin installed: the skill copies
[`scripts/api_contract.py`](../scripts/api_contract.py) to `.eng-skills/api-design/api_contract.py` in the
project, next to the tailoring it reads, and wires the three commands into the pipeline as a diff the user
accepts.

Every check exits `0` passed, `1` failed, `2` not run, and ends its output with the findings block of the
reviewer report (`source: check`). In CI a not-run check fails the job too: its first line says why it did not
run, so a missing tool or ref is never mistaken for a pass.

| Check | What it does | Not run when |
|---|---|---|
| `contract-drift` | Runs the tailoring's `generate` command and fails when `contract_path` then differs from the committed file, or is missing. | `contract_source` is not `code`; the generate command fails. |
| `contract-compat` | Compares `contract_path` with its version on `base_ref`, with `oasdiff breaking`, and fails on a breaking change the `version_policy` does not allow. Passes when `base_ref` has no contract yet. | `oasdiff` or `git` is not on the path; `base_ref` does not resolve (shallow clone). |
| `error-format` | Fails when a `4xx`, `5xx` or `default` response of the contract has no body in `error_media_type`, or when `error_schema` does not list its codes as an enum of `error_code_field`. | There is no contract file. |

## Requirements in the project

- Python 3.10 or later, standard library only.
- `oasdiff` for `contract-compat`, pinned by the project: in GitHub Actions, install a fixed release in the job
  (for example `go install github.com/oasdiff/oasdiff@v1.42.0`, or its release binary). It reads OpenAPI 3.0
  and 3.1, resolves references, and classifies several hundred kinds of change; the script only reads its JSON
  and applies the version policy.
- A checkout with the base branch: `fetch-depth: 0`, or a fetch of `base_ref` before the check.

The survey runs `python3 <skill>/scripts/api_contract.py inventory` from the skill's own folder: it is not a
check and writes no findings.
