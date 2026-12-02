using System.Text.Json;
using GymNet.BuildingBlocks.Application;
using GymNet.BuildingBlocks.Domain;
using GymNet.Infrastructure.Outbox;
using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.Storage;

namespace GymNet.Infrastructure.Persistence;

public class UnitOfWork<TContext>(TContext db, TimeProvider clock) : IUnitOfWork where TContext : DbContext
{
    private IDbContextTransaction? _transaction;

    public async Task BeginAsync(CancellationToken ct = default)
    {
        if (_transaction is not null) throw new InvalidOperationException("Transaction already open");
        _transaction = await db.Database.BeginTransactionAsync(ct);
    }

    public async Task CommitAsync(CancellationToken ct = default)
    {
        if (_transaction is null) throw new InvalidOperationException("No open transaction");
        WriteDomainEventsToOutbox();
        await db.SaveChangesAsync(ct);
        await _transaction.CommitAsync(ct);
        await DisposeTransactionAsync();
    }

    public async Task RollbackAsync(CancellationToken ct = default)
    {
        if (_transaction is null) return;
        await _transaction.RollbackAsync(ct);
        db.ChangeTracker.Clear();
        await DisposeTransactionAsync();
    }

    private void WriteDomainEventsToOutbox()
    {
        var aggregates = db.ChangeTracker.Entries<AggregateRoot>()
            .Select(e => e.Entity).Where(a => a.DomainEvents.Count > 0).ToList();

        foreach (var aggregate in aggregates)
        {
            foreach (var domainEvent in aggregate.DomainEvents)
            {
                db.Set<OutboxMessage>().Add(new OutboxMessage
                {
                    Id = Guid.NewGuid(),
                    Type = domainEvent.GetType().AssemblyQualifiedName!,
                    Payload = JsonSerializer.Serialize(domainEvent, domainEvent.GetType()),
                    OccurredAt = domainEvent.OccurredAt,
                    StoredAt = clock.GetUtcNow()
                });
            }
            aggregate.ClearDomainEvents();
        }
    }

    private async Task DisposeTransactionAsync()
    {
        await _transaction!.DisposeAsync();
        _transaction = null;
    }
}
