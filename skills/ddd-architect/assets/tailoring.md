# Tailoring: ddd-architect

How this project applies domain-driven design. Read by the `ddd-architect` skill and the `ddd-reviewer`
agent. Edit the values, keep the keys.

```ddd-config
# Stack reference to apply (references/stacks/<stack>.md in the skill); none when the skill has no reference.
stack: dotnet
# Topology variant: modular-monolith (vertical slices, one module per context) or layered-services
# (one service per context, layered, one aggregate per root).
topology: modular-monolith
# Source folder per bounded context, as module: path.
modules:
  - {Context}: src/Modules/{Context}
# Aggregate ids: strongly-typed (DDD-T11) or primitive.
ids: strongly-typed
# Status with behaviour: enumeration (DDD-T14) or enum.
status: enumeration
# Persistence access: repository (one per root) or dbcontext (the module's context, DDD-T7 variant).
persistence: repository
# Read side: projection (DTOs from the write store) or read-model (separate store fed by events).
read_side: projection
# Where the project's ADRs live; decisions go to the adr skill.
adr_dir: docs/adr
# Language of the documents this skill writes.
language: en
```

## Pattern choices

{Project-specific adaptations of the tactical patterns: base classes in use, naming, where events and
contracts live. Rules waived or specialised belong in ADRs, not here.}
