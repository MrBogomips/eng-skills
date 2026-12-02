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

The local choices of each tactical pattern (`references/patterns/` in the skill), as this project makes them.
Leave a line out when the project has not chosen; the skill then follows the code or asks. Rules waived or
specialised belong in ADRs, not here.

- Aggregate base classes: {AggregateRoot<TId> / Entity<TId> in BuildingBlocks | plain conventions}
- Concurrency token: {application-managed version | database row version}
- Operation outcome: {Result / Result<T> | domain exceptions | discriminated unions}
- Value objects: {records | ValueObject base class}; mapping {owned types | complex types | converters}
- Domain events to outbox: {SaveChanges interceptor | unit of work | handler}; dispatcher {hosted service | broker library}
- Read side tooling: {EF Core projections | Dapper | raw SQL}
- Architecture tests: {NetArchTest | ArchUnitNET | none}

## Evidence

Written by an audit: the reference implementation of each pattern above, the project's template for new code.
When one of these files changed after the commit, the skill warns before a review or a design that a project
template changed and asks for a careful look at it.

Commit: {short hash} · Audited: {YYYY-MM-DD}

- {Aggregate root}: {src/Lending/Loan.cs:12}
