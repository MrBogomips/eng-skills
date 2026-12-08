# Value object

**Applies to**: Concepts defined by their value and without identity of their own (amounts, periods, addresses).

**Contract**
- Immutable: an operation returns a new value.
- Equal by value, never by reference.
- Valid by construction: an invalid value cannot exist.
- Persisted as a value, inside its owner, not as an entity with its own identity (DDD-T10).

**Minimal shape: .NET**

    public sealed record Price(decimal Amount, Currency Currency);
    // validation in a factory or the constructor; mapping with OwnsOne / ComplexProperty / a converter

**Local choices**
- `record`, `readonly record struct`, or a base class with explicit equality components (when member-wise
  equality is wrong, e.g. collections or case-insensitive text).
- Validation in the constructor (throws) or in a factory returning the project's operation outcome.
- Mapping: owned type, complex type (EF Core 8+), JSON column, or converter for single-value types.
