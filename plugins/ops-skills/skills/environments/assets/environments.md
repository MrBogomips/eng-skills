---
# stack: dotnet | java are read by the check. For any other, list in `reads` the settings the service needs.
# path: the folder with the service's settings files. also: other folders whose code reads settings for it.
# container: its name in Compose and Kubernetes files, when it is not `name`.
services:
  - {name: gate, path: src/Gate, stack: dotnet, also: [src/Shared], container: gate-api}
  - {name: billing, path: billing, stack: java}
  - {name: kiosk, path: kiosk, stack: python, reads: [GATE_URL]}
# One entry per environment. production: true for the one users are on.
# runtime_name: picks the framework's own files (appsettings.<name>.json, application-<name>.yml).
# files: other files that give settings (.env, JSON, YAML, properties, Compose, Kubernetes).
# store: names given outside the repository, by a secret store or the platform. An entry of `files` or `store` holds for
# every service, or for those of its `services`.
# local: true for a developer's machine, whose throwaway passwords may be in the repository.
environments:
  - name: trial
    runtime_name: Trial
    files: [deploy/trial.env, {path: deploy/trial-billing.env, services: [billing]}]
    store: ["Card:Pin"]
  - name: live
    runtime_name: Live
    production: true
    files: [deploy/live.env]
    store: ["Card:Pin", {name: "ConnectionStrings:Gate", services: [gate]}]
# Names of all the settings that hold secrets.
secrets: ["Card:Pin", "ConnectionStrings:Gate"]
# Settings that must not lead another environment where they lead production: databases, brokers, accounts. Leave out a
# host name that resolves inside each environment. [] when nothing has to be kept apart; without the key the check does
# not run.
isolated: ["ConnectionStrings:Gate"]
# Settings a service works without. Missing ones, and their defaults in the code, are not findings.
optional: ["Card:ReceiptText"]
# Findings that were there already: still printed, but they do not fail the check. name: as the finding prints it, or the
# file for OPS-E4. in: the environments of OPS-E1 and OPS-E3, the files of OPS-E2; elsewhere the finding is a new one.
# service: the one that reads the setting, when several have the same finding.
# decision: the accepted decision that waives it, if any.
known:
  - {rule: OPS-E2, name: SMTP_PASSWORD, in: [deploy/trial.env]}
  - {rule: OPS-E4, name: src/Gate/Tariff.cs}
# All seven. option: a value of references/choices.md, other with `product`, or open with `missing`.
# decision: the accepted decision, or null; with one, reason and discarded may be left out.
choices:
  hosting:
    option: cloud-containers
    product: the vendor's container service
    reference: the vendor's skill, or the page read
    reason: two people operate it, and nobody at night
    discarded: {cloud-machines: patching is ours, cloud-functions: "the gate must answer at once; 20 a month less"}
    reopen_when: the monthly cost passes 80% of the limit for two months
    decision: null
  gateway:
    option: open
    missing: whether a partner will call the service
# environment: a name, a list, or all; every environment but the local ones has a line.
# basis: invoice | list-price (both with source and checked_on) | estimate.
costs:
  currency: EUR
  monthly_limit: 250
  lines:
    - {item: containers, environment: live, monthly: 70, basis: list-price, source: "the vendor's price page", checked_on: 2026-12-01}
    - {item: containers and database, environment: trial, monthly: 15, basis: estimate}
---

# environments

Where this project's services run and what each environment gives them. Written by the `environments` skill; the keys
above are read by scripts.

## Notes

