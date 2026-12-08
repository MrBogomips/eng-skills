# Pipeline behaviour

**Applies to**: Handlers behind a dispatcher, and new handlers in code that has none yet.

**Contract**
- Authorization, validation, logging of rejected outcomes, the transaction and the retry on a concurrency
  conflict run once, in behaviours around every handler (CA-A2). The transaction is the unit of work's (CA-A1).
- A handler holds the use case only: load, call the domain, save. It declares what the behaviours need
  (permission, validator) instead of doing it.
- When the project has no pipeline yet, a new handler still keeps these concerns out of its use-case code (a
  validator class, a permission declared on the command) and the gap is reported, not copied.

**Minimal shape: .NET**

    public interface IPipelineBehavior<TCommand, TResult>
    {
        Task<TResult> Handle(TCommand command, Func<Task<TResult>> next, CancellationToken ct);
    }
    public sealed record RenewLoan(LoanId Loan) : ICommand<Result<LoanId>>, IRequirePermission { ... }

**Local choices**
- MediatR behaviours, the project's own dispatcher with decorators, or endpoint filters for the HTTP edge.
- Order of the behaviours (usually logging, authorization, validation, transaction).
