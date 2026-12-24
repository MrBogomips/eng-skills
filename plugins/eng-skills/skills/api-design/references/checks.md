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
  - id: message-contract
    run: "python3 .eng-skills/api-design/api_contract.py messages"
    rules: [API-M1, API-M2]
---

# Checks of api-design

The project runs these checks in its own CI, with no plugin installed: the skill copies
[`scripts/api_contract.py`](../scripts/api_contract.py) to `.eng-skills/api-design/api_contract.py` in the
project, next to the tailoring it reads, and wires the commands into the pipeline as a diff the user
accepts.

Every check exits `0` passed, `1` failed, `2` not run, and ends its output with the findings block of the
reviewer report (`source: check`). In CI a not-run check fails the job too: its first line says why it did not
run, so a missing tool or ref is never mistaken for a pass.

| Check | What it does | Not run when |
|---|---|---|
| `contract-drift` | Runs the tailoring's `generate` command and fails when `contract_path` then differs from the committed file, or is missing. With `--restore` it puts the file back as it was (reviews change nothing). | `contract_source` is not `code`; the generate command fails; no `git`, or not a work tree. |
| `contract-compat` | Compares `contract_path` with its version on `base_ref`, with `oasdiff breaking`, and fails on a breaking change the `version_policy` does not allow. Passes when `base_ref` has no contract yet. | `oasdiff` or `git` is not on the path; `base_ref` does not resolve (shallow clone). |
| `error-format` | Fails when a `4xx`, `5xx` or `default` response of the contract has no body in `error_media_type`, or when `error_schema` does not list its codes as an enum of `error_code_field`. | There is no contract file. |
| `message-contract` | Compares the examples in `messages_path` with those of the commit the branch started from, and fails when one changed, or is gone and not in `messages_retired`. Layout and the order of the keys do not count; the type of a value does. A folder that moved is followed. Fails on an example that is not JSON, and when there is none and none was retired. | `messages_path` or `base_ref` is not set; no `git`; no common commit with `base_ref` (shallow clone); `HEAD` is already in `base_ref` and `--base` was not given. What is in the folder is judged all the same. |

## Requirements in the project

- Python 3.10 or later, standard library only.
- `oasdiff` for `contract-compat`, pinned by the project to one release. The script only reads its JSON
  output and applies the version policy.
- A contract in JSON: this version does not read YAML.
- `message-contract` reads files that end in `.json`, one example each; whether the code produces or reads them is what
  the project's own tests say. A published example that is not JSON can be repaired, and nothing compares the repair
  with what was sent: the line of the result counts it as not compared, and `not_run` names the check. Read it by hand.
  `messages_retired` stays on one line: `[loan-due.v1.json, …]`.
- A checkout with the base branch: `fetch-depth: 0`, or a fetch of `base_ref` before the check.

The survey runs `python3 <skill>/scripts/api_contract.py inventory` from the skill's own folder: it is not a
check and writes no findings.
