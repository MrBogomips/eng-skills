# Persistence errors behind the application

**Applies to**: Handlers and application services that meet database failures (duplicates, conflicts, transient errors). Not to infrastructure adapters.

**Contract**
- No handler or application service names a database driver, an error code of the database (`23505`), a
  constraint name or an ORM exception type (CA-D2).
- Infrastructure (repository, unit of work or an interceptor) turns those into outcomes the application owns: a
  duplicate, a concurrency conflict, a transient failure.
- The application decides what each outcome means for the use case; infrastructure never does.

**Minimal shape: .NET**

    // Application
    public sealed record DuplicateKey(string What) : PersistenceOutcome;
    Task<Result<PersistenceOutcome>> CommitAsync(CancellationToken ct);   // on the unit of work
    // Infrastructure: catch DbUpdateException / PostgresException there, map to DuplicateKey

**Local choices**
- Where the translation happens: repository, unit of work, or a `SaveChanges` interceptor.
- Outcome style: the project's (`Result`, exceptions of its own, unions).
