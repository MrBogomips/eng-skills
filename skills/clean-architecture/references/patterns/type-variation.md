# One owner for a variation by type

**Applies to**: Behaviour that varies with the value of one type in two places or more.

**Contract**
- Behaviour that varies with a type (a plan, a category, a channel) is decided in one place: the type itself, a
  strategy per value, or one table (CA-P2).
- Adding a value changes that one place; no other `switch` on the same type appears in handlers or services.
- When code already has several copies, new code extends the owner if one exists, or creates it and points the
  copies to it in the report: never adds another copy.

**Minimal shape: .NET**

    public sealed class LoanTier : Enumeration          // or a record with a static table
    {
        public static readonly LoanTier Standard = new(1, nameof(Standard), maxDays: 21, renewalFee: 0m);
        public int MaxDays { get; } public decimal RenewalFee { get; }
    }

**Local choices**
- Enumeration class, a dictionary keyed by the enum, or a strategy per value registered in DI.
- Where the table lives when several modules read it (the owning module's contract, a shared kernel).
