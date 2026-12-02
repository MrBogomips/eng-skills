using System.Text.Json;
using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.Diagnostics;

namespace BuildingBlocks.Domain;

/// A fact that happened in an aggregate, named in the past tense (DDD-T4).
public interface IDomainEvent
{
    DateTimeOffset OccurredAt { get; }
}

/// Outbox row: written in the same transaction as the aggregate change that raised the event.
public sealed class OutboxMessage
{
    public Guid Id { get; init; } = Guid.CreateVersion7();
    public string Type { get; init; } = "";
    public string Payload { get; init; } = "";
    public DateTimeOffset OccurredAt { get; init; }
    public DateTimeOffset? ProcessedAt { get; set; }
    public string? Error { get; set; }
}

/// Moves the events raised by tracked aggregate roots into the outbox before SaveChanges commits, so
/// the change and its events are stored atomically. Register it on each module's DbContext and map
/// OutboxMessage in that module's schema.
public sealed class OutboxInterceptor : SaveChangesInterceptor
{
    public override ValueTask<InterceptionResult<int>> SavingChangesAsync(
        DbContextEventData eventData, InterceptionResult<int> result, CancellationToken ct = default)
    {
        if (eventData.Context is { } db)
        {
            var roots = db.ChangeTracker.Entries()
                .Select(e => e.Entity)
                .OfType<IHasDomainEvents>()
                .Where(r => r.DomainEvents.Count > 0)
                .ToList();
            foreach (var root in roots)
            {
                db.Set<OutboxMessage>().AddRange(root.DomainEvents.Select(e => new OutboxMessage
                {
                    Type = e.GetType().AssemblyQualifiedName!,
                    Payload = JsonSerializer.Serialize(e, e.GetType()),
                    OccurredAt = e.OccurredAt,
                }));
                root.ClearDomainEvents();
            }
        }
        return base.SavingChangesAsync(eventData, result, ct);
    }
}

/// Implemented by AggregateRoot<TId>; lets the interceptor find roots whatever their id type.
public interface IHasDomainEvents
{
    IReadOnlyCollection<IDomainEvent> DomainEvents { get; }
    void ClearDomainEvents();
}

// Dispatcher (a BackgroundService per module): read unprocessed OutboxMessage rows in OccurredAt order,
// deserialize by Type, publish to the in-process bus or the broker, set ProcessedAt; on failure set Error and
// retry later. Handlers must be idempotent: delivery is at least once.
