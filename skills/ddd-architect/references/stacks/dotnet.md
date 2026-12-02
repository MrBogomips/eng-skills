# Stack reference: .NET and EF Core

What is characteristic of .NET and EF Core when applying the catalogue rules. The contracts, minimal shapes
and local choices of each pattern are in `references/patterns/`; this page adds what the stack makes easy to
get wrong.

## Per rule

The middle column is what breaks the rule in .NET, and a review reports it. The last column is a common choice,
never binding: the project's *Pattern choices* in the tailoring decide the form, and a different form that meets
the contract is not a finding.

| Rule | Breaks the rule | A common choice |
|---|---|---|
| DDD-T1 | A `DbSet` or a handler writing a child; a public mutable collection | Children as `OwnsMany`; a private `List<T>` exposed as `IReadOnlyCollection<T>`, field access mode |
| DDD-T2 | A navigation property to another root, or an `Include` across roots | `OtherId` on the aggregate; joins only in the read side |
| DDD-T3 | A `TransactionScope`, a shared `DbConnection` or `UseTransaction` spanning aggregates or modules' contexts | One `SaveChangesAsync` per command |
| DDD-T4 | `SaveChanges` followed by a publish; a direct call into another module's write side | Events collected on the root and written to the outbox in the same `SaveChanges` (interceptor, unit of work or handler) |
| DDD-T5 | `ToTable` pointing at another module's schema; one module's `DbContext` mapping another's entity | One `DbContext` and one schema per module, guarded by architecture tests |
| DDD-T6 | A database row version (`IsRowVersion()`, PostgreSQL `xmin`) when children live in their own table: their changes do not touch the root's row | An application-managed version mapped with `IsConcurrencyToken()` and bumped by every behaviour method |
| DDD-T7 | A generic repository over any class, `GetAll` on a repository | A repository per root, or the module's `DbContext` (tailoring `persistence: dbcontext`) |
| DDD-T8 | Public setters, mutable collections, outcome styles mixed in one module | `private set` or `init`, a private constructor for EF, behaviour methods |
| DDD-T10 | A class with setters, reference equality, mapping as an entity | `record` with validation at creation, mapped with `OwnsOne` or `ComplexProperty` (EF Core 8+) |
| DDD-T11 | `Guid` parameters for different aggregates | `readonly record struct OrderId(Guid Value)` with a value converter |
| DDD-T12 | `ToListAsync()` on entities followed by an in-memory mapping | `AsNoTracking()` plus `Select` into a DTO, filtered and aggregated in SQL |
| DDD-T14 | `switch` blocks on a status spread across handlers | A class with static instances and its transitions, mapped by name or id |

## Topology variants

The tailoring selects one.

- **modular-monolith**: one deployable; one module per bounded context, in vertical slices (a folder per
  feature with its command, handler and endpoint); modules talk through integration events and public
  contracts assemblies; architecture tests keep modules from referencing each other's internals.
- **layered-services**: one service per bounded context, layered (API, application, domain, infrastructure);
  the domain project references nothing but the building blocks; services integrate through a broker, with
  the outbox on the publishing side and an inbox (idempotency) on the consuming side.

## Architecture tests

NetArchTest or ArchUnitNET, in a test project that references every module: module isolation, domain free
of infrastructure, no navigation between roots (`references/patterns/architecture-tests.md`).
