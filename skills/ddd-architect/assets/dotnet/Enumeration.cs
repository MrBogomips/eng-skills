using System.Reflection;

namespace BuildingBlocks.Domain;

/// Base for statuses and kinds that carry behaviour (DDD-T14): each instance is a static field of the
/// derived class, which also owns the rules for moving between instances.
public abstract class Enumeration : IComparable<Enumeration>
{
    public int Id { get; }
    public string Name { get; }

    protected Enumeration(int id, string name) { Id = id; Name = name; }

    public static IReadOnlyList<T> All<T>() where T : Enumeration =>
        typeof(T).GetFields(BindingFlags.Public | BindingFlags.Static | BindingFlags.DeclaredOnly)
            .Select(f => f.GetValue(null)).OfType<T>().ToList();

    public static T FromName<T>(string name) where T : Enumeration =>
        All<T>().SingleOrDefault(e => e.Name == name)
        ?? throw new ArgumentException($"'{name}' is not a valid {typeof(T).Name}");

    public override string ToString() => Name;
    public override bool Equals(object? obj) => obj is Enumeration other && GetType() == other.GetType() && Id == other.Id;
    public override int GetHashCode() => HashCode.Combine(GetType(), Id);
    public int CompareTo(Enumeration? other) => Id.CompareTo(other?.Id);
}

// Example: the transitions live in the status, the aggregate asks it.
// public sealed class TicketOrderStatus : Enumeration
// {
//     public static readonly TicketOrderStatus Reserved = new(1, nameof(Reserved));
//     public static readonly TicketOrderStatus Paid = new(2, nameof(Paid));
//     public static readonly TicketOrderStatus Cancelled = new(3, nameof(Cancelled));
//     private TicketOrderStatus(int id, string name) : base(id, name) { }
//     public bool CanMoveTo(TicketOrderStatus next) =>
//         this == Reserved && (next == Paid || next == Cancelled);
// }
// Mapping: builder.Property(o => o.Status).HasConversion(s => s.Name, n => Enumeration.FromName<TicketOrderStatus>(n));
