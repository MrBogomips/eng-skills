# Survey of where a system runs and what configures it

The survey describes, with evidence, and judges nothing: no findings, no severities, no "should", no first things to
fix. Every reference is `path:line`. Say what a framework does by default only as "by default", never as something
read in the repository. The value of a secret is never copied.

Fixed sections, in this order. A section with nothing to show says "none found" and what was searched.

```markdown
# Environments survey: {system}

{YYYY-MM-DD} · Commit: {short hash} · Scope: {paths} · Decisions read: {identifiers, or none} · Tailoring: {path, or none}

## Environments

| Environment | Where it runs | Deployed by | Settings files | Resources in infrastructure code |
|---|---|---|---|---|

## Settings

{The output of the `table` command, unchanged: Setting, Service, Read at, Secret, one column per environment. For a
service it does not read, or when it does not run, the same columns filled by hand, and a line that says so. Below it, how each framework orders its sources, and the settings the
command does not read.}

## Shared between environments

| What | Environments | Where |
|---|---|---|

## Differences outside the settings

| Difference | Where |
|---|---|

{Tests on the environment's name, different builds or versions, steps by hand.}

## Platform

| Choice | What is there | Where |
|---|---|---|

{One row per choice: environments, configuration, hosting, iac, deployment_units, broker, gateway.}

## Not present

{What was looked for and not found, one line each.}

## Coverage

Read in full: … · Sampled: … · Not read: …
```
