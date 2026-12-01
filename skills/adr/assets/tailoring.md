# Tailoring: adr

How this project keeps its architecture decision records. Read by the `adr` skill and the `adr-reviewer`
agent; the `adr-config` block is also read by `adr_index.py`. Edit the values, keep the keys.

```adr-config
# Where the register lives, relative to the project root.
adr_dir: docs/adr
archive_dir: docs/adr/archive
# Index file inside adr_dir (and inside archive_dir for the archive index).
index_file: README.md
# ADR file name; group 1 is the ID.
file_pattern: ^(\d{3,5})-.+\.md$
# Template: path of the project's own template (an ADR or a file), or none for the skill's structure.
template: none
# Language the ADRs are written in.
language: en
# Field names, alternatives separated by |. rule_field: none when the template has no rule field.
status_field: status
rule_field: rule
scope_field: scope
# Status wording used in this register.
statuses: proposed|accepted|rejected|deprecated|superseded by {id}
# Statuses that take an ADR out of force (superseded, deprecated, rejected).
superseded_pattern: (?i)superseded|deprecated|rejected
# Section headings of the skill's structure, in the register's language (template: none only).
# The adr skill ships presets for some languages (its references/presets-<language>.md).
headings: Status|Context|Decision drivers|Options considered|Decision|Consequences|Verification|When to revisit|References
consequence_labels: Positive|Negative, accepted|Risks and mitigations
# Index column labels.
labels: ADR|Title|Status|Rule|Scope
# Controlled vocabulary for scope.
scope_values: repo|backend|frontend|infrastructure
```

## Notes

{Project rules on ADRs the block does not hold: who accepts an ADR, the spec-driven framework whose
change workflow ADR moves go through, anything else.}
