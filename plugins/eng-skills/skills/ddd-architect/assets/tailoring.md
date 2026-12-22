---
# Stack reference to apply (references/stacks/<stack>.md in the skill); none when the skill has no reference.
stack: dotnet
# Topology variant: modular-monolith (vertical slices, one module per context) or layered-services
# (one service per context, layered, one aggregate per root).
topology: modular-monolith
# Source folder per bounded context, one `name: path` line each.
modules:
  '{Context}': 'src/Modules/{Context}'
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
# Folder of the pattern reference files, one per adopted pattern (assets/pattern-reference.md in the skill).
pattern_refs: docs/patterns
# Language of the documents this skill writes.
language: en
---

# Tailoring: ddd-architect

How this project applies domain-driven design. Read by the `ddd-architect` skill and the `ddd-reviewer`
agent from the keys of the front matter above. Written by the `ddd-architect` skill: edit the values, keep
the keys.

## Pattern choices

The local choices of each tactical pattern (`references/patterns/` in the skill), as this project makes them.
Leave a line out when the project has not chosen; the skill then follows the code or asks. Rules waived or
specialised belong in ADRs, not here; the reference implementation of each pattern, in the files under
`pattern_refs`.

- Aggregate base classes: {AggregateRoot<TId> / Entity<TId> in BuildingBlocks | plain conventions}
- Concurrency token: {application-managed version | database row version}
- Operation outcome: {Result / Result<T> | domain exceptions | discriminated unions}
- Value objects: {records | ValueObject base class}; mapping {owned types | complex types | converters}
- Domain events to outbox: {SaveChanges interceptor | unit of work | handler}; dispatcher {hosted service | broker library}
- Read side tooling: {EF Core projections | Dapper | raw SQL}
- Architecture tests: {NetArchTest | ArchUnitNET | none}

