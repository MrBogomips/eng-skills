---
pinning: exact-version             # SEC-S1: exact-version | bracketed (NuGet) | lock-file (NuGet, Gradle), or {nuget: …, gradle: …}
sdk_roll_forward: null             # SEC-S5, .NET only: the rollForward value global.json must have
sources:                           # SEC-S2, SEC-S3: one entry per package source a person allows
  - {key: "<key>", url: "<address, from the survey>", origin: setup, decision: null}
decisions_dir: null                # folder of the decision register, for sources added later and for exceptions
exceptions: []                     # {rule, subject, decision}: waives only with an accepted decision that lists the rule
vulnerability_command: null        # SEC-S6: the tool and its options, {report} where it writes its SARIF report
vulnerability_proof: []            # SEC-S6: {ecosystem, command, reported}: the tool was seen to report a planted package
script: .sec-skills/scripts/supply_chain.py
script_version: "0.5.0"
---

# Supply chain tailoring

Read by the checks of `.sec-skills/scripts/supply_chain.py`. A source added after setup has `origin: added` and the
identifier of the decision that accepted it in `decision`.

## To confirm

- <what was chosen without a person, and why>

## Notes
