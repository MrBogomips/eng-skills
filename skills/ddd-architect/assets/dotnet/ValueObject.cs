namespace BuildingBlocks.Domain;

/// Base for value objects that need custom equality. Prefer a C# record when member-wise equality fits.
public abstract class ValueObject : IEquatable<ValueObject>
{
    protected abstract IEnumerable<object?> EqualityComponents();

    public bool Equals(ValueObject? other) =>
        other is not null && GetType() == other.GetType()
        && EqualityComponents().SequenceEqual(other.EqualityComponents());

    public override bool Equals(object? obj) => obj is ValueObject other && Equals(other);

    public override int GetHashCode() =>
        EqualityComponents().Aggregate(0, (hash, c) => HashCode.Combine(hash, c));

    public static bool operator ==(ValueObject? a, ValueObject? b) => Equals(a, b);
    public static bool operator !=(ValueObject? a, ValueObject? b) => !Equals(a, b);
}

// Example: an immutable value object as a record, validated at creation.
// public sealed record Price
// {
//     public decimal Amount { get; }
//     public string Currency { get; }
//     private Price(decimal amount, string currency) { Amount = amount; Currency = currency; }
//     public static Result<Price> Create(decimal amount, string currency) =>
//         amount < 0 ? Result.Failure<Price>("price.negative") : Result.Success(new Price(amount, currency));
//     public Price Add(Price other) =>
//         other.Currency == Currency ? new Price(Amount + other.Amount, Currency)
//                                    : throw new InvalidOperationException("Different currencies");
// }
