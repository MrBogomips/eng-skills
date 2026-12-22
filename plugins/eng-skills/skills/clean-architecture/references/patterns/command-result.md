# Command result

**Applies to**: Commands and their handlers. Not to queries.

**Contract**
- A command returns at most the identifier it created and its outcome (CA-A3). It never builds a view by
  querying after the change: that is a query, served by the read side (DDD-T12).
- What the caller shows next comes from a query, or from data the caller already holds.

**Minimal shape: .NET**

    public sealed record RenewLoan(LoanId Loan) : ICommand<Result<LoanId>>;
    // The endpoint returns 201/200 with the id; the client calls GET /loans/{id} for the view.

**Local choices**
- Id only, `Result<Id>`, or 202 with a location header.
- Whether the endpoint chains the query for the caller (one HTTP response, two operations).
