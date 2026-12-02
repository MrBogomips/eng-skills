namespace BuildingBlocks.Domain;

/// Base for entities inside an aggregate. Identity, not attributes, makes two entities equal.
public abstract class Entity<TId> where TId : notnull
{
    public TId Id { get; protected init; } = default!;

    public override bool Equals(object? obj) =>
        obj is Entity<TId> other && GetType() == other.GetType() && Id.Equals(other.Id);

    public override int GetHashCode() => HashCode.Combine(GetType(), Id);
}

/// Base for aggregate roots: the only entry point that changes the aggregate, the holder of its
/// concurrency token and of the domain events raised in the current transaction.
public abstract class AggregateRoot<TId> : Entity<TId>, IHasDomainEvents where TId : notnull
{
    private readonly List<IDomainEvent> _events = new();

    /// Concurrency token (DDD-T6), managed by the application: map it with IsConcurrencyToken(), not as a
    /// database row version, so that a change to an owned child (another table) still bumps it.
    public uint Version { get; private set; }

    public IReadOnlyCollection<IDomainEvent> DomainEvents => _events;

    protected void Raise(IDomainEvent domainEvent) => _events.Add(domainEvent);

    /// Call from every behaviour method that changes the aggregate, children included.
    protected void Touch() => Version++;

    public void ClearDomainEvents() => _events.Clear();
}
