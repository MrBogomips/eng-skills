---
# stack: dotnet | java are read by the checks. path: the folder with the service's settings files.
# also: other folders whose code reads settings for the service.
services:
  - {name: gate, path: src/Gate, stack: dotnet, also: [src/Shared]}
  - {name: billing, path: billing, stack: java}
# One entry per environment. runtime_name picks the framework's own files (appsettings.<name>.json,
# application-<name>.yml). files: other files that give settings (.env, JSON, YAML, properties, Compose, Kubernetes),
# for every service or for the ones named. store: names given outside the repository, by a secret store or the platform.
# local: true for a developer's machine, whose throwaway passwords may be in the repository.
environments:
  - name: trial
    runtime_name: Trial
    files: [deploy/trial.env, {path: deploy/trial-billing.env, services: [billing]}]
    store: ["Card:Pin"]
  - name: live
    runtime_name: Live
    files: [deploy/live.env]
    store: ["Card:Pin", "ConnectionStrings:Gate"]
# Names of the settings that hold secrets. Names that say so, such as a password, are recognised without it.
secrets: ["Card:Pin", "ConnectionStrings:Gate"]
# Settings that must lead to a different place in each environment: databases, brokers, accounts. Leave out a host name
# that resolves inside each environment. [] when they may share everything; without the key the check does not run.
isolated: ["ConnectionStrings:Gate"]
# All seven. option: a value of references/choices.md, or open with `missing`. decision: the accepted decision, or null.
choices:
  hosting:
    option: cloud-containers
    product: the vendor's container service
    reason: two people operate it, and nobody at night
    discarded: {cloud-machines: patching is ours, cloud-functions: the gate must answer at once}
    reopen_when: the monthly cost passes 80% of the limit for two months
    decision: null
  gateway:
    option: open
    missing: whether a partner will call the service
# Every environment included. basis: invoice | list-price (both with source and checked_on) | estimate.
costs:
  currency: EUR
  monthly_limit: 250
  lines:
    - {item: "containers, live", monthly: 70, basis: list-price, source: "the vendor's price page", checked_on: 2026-01-05}
    - {item: "database, trial", monthly: 15, basis: estimate}
---

# environments

Where this project's services run and what each environment gives them. Written by the `environments` skill; the keys
above are read by scripts.

## Notes

