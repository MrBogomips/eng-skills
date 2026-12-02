# Stack reference: .NET and EF Core

What the catalogue rules look like in .NET. Skeletons are in `assets/dotnet/`: copy only the ones the project
lacks, into its building-blocks project, with its namespace, and adapt them to the base classes it already has.

## Per rule

| Rule | In .NET |
|---|---|
| DDD-T1 | Map children with `OwnsMany` or as entities with no `DbSet` of their own; the root holds a private `List<T>` exposed as `IReadOnlyCollection<T>`, mapped with `UsePropertyAccessMode(PropertyAccessMode.Field)`. |
| DDD-T2 | The aggregate holds `OtherId`, never a navigation to another root. A query that needs both joins in the read side. |
| DDD-T3 | One `SaveChangesAsync` per command, on one aggregate. Never a `TransactionScope`, a shared `DbConnection` or `UseTransaction` spanning modules' contexts. |
| DDD-T4 | The root collects events (`AggregateRoot.Raise`); a `SaveChangesInterceptor` writes them to the outbox table in the same `SaveChanges`; a background dispatcher publishes them and marks them processed; handlers are idempotent. Skeleton: `DomainEvents.cs`. |
| DDD-T5 | One `DbContext` per module, one schema per module; no `ToTable` pointing at another module's schema. Guard it with architecture tests. |
| DDD-T6 | A version on the root only. A database row version (`IsRowVersion()`, PostgreSQL `xmin`) misses changes to children stored in their own table; prefer an application-managed `Version` mapped with `IsConcurrencyToken()` and bumped by every behaviour method (`AggregateRoot.Touch`). |
| DDD-T7 | `IRepository<TRoot>` constrained to `AggregateRoot<TId>`; no generic repository over any class, no `GetAll`. |
| DDD-T8 | `private set` or `init`; private parameterless constructor for EF; behaviour methods that return `Result` or throw a domain exception. |
| DDD-T10 | `record` or `readonly record struct` with validation in the factory; map with `OwnsOne`, `ComplexProperty` (EF Core 8+) or a value converter for single-value types. Skeleton: `ValueObject.cs` for value objects that need custom equality. |
| DDD-T11 | `readonly record struct OrderId(Guid Value)` with a `ValueConverter` registered in `ConfigureConventions`. Skeleton: `StronglyTypedId.cs`. |
| DDD-T12 | `AsNoTracking()` plus `Select` into a DTO, filtered and aggregated in SQL; never `ToListAsync()` on entities followed by an in-memory mapping. |
| DDD-T14 | A class with static instances and the transitions it allows, mapped with a value converter on its name or id. Skeleton: `Enumeration.cs`. |

## Topology variants

The tailoring selects one.

- **modular-monolith**: one deployable; one module per bounded context, in vertical slices (a folder per
  feature with its command, handler and endpoint); modules talk through integration events and public
  contracts assemblies; architecture tests keep modules from referencing each other's internals.
- **layered-services**: one service per bounded context, layered (API, application, domain, infrastructure);
  the domain project references nothing but the building blocks; services integrate through a broker, with
  the outbox on the publishing side and an inbox (idempotency) on the consuming side.

## Architecture tests

NetArchTest or ArchUnitNET, in a test project that references every module. Skeleton:
`ArchitectureTests.cs` (module isolation, domain free of infrastructure, no navigation between roots).
