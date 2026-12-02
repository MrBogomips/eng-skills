using System.Text.Json;
using GymNet.BuildingBlocks;
using GymNet.BuildingBlocks.Messaging;
using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.Diagnostics;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Hosting;
using Microsoft.Extensions.Logging;

namespace GymNet.Infrastructure;

public class OutboxMessage
{
    public Guid Id { get; set; }
    public string Type { get; set; } = "";
    public string Payload { get; set; } = "";
    public DateTimeOffset OccurredAt { get; set; }
    public DateTimeOffset? ProcessedAt { get; set; }
}

public class DomainEventsToOutboxInterceptor : SaveChangesInterceptor
{
    public override ValueTask<InterceptionResult<int>> SavingChangesAsync(
        DbContextEventData eventData, InterceptionResult<int> result, CancellationToken ct = default)
    {
        var context = eventData.Context!;
        var entities = context.ChangeTracker.Entries<Entity>()
            .Select(e => e.Entity).Where(e => e.DomainEvents.Count > 0).ToList();

        foreach (var entity in entities)
        {
            foreach (var domainEvent in entity.DomainEvents)
            {
                context.Set<OutboxMessage>().Add(new OutboxMessage
                {
                    Id = Guid.NewGuid(),
                    Type = domainEvent.GetType().AssemblyQualifiedName!,
                    Payload = JsonSerializer.Serialize(domainEvent, domainEvent.GetType()),
                    OccurredAt = domainEvent.OccurredAt
                });
            }
            entity.ClearDomainEvents();
        }
        return base.SavingChangesAsync(eventData, result, ct);
    }
}

public class OutboxProcessor<TContext>(IServiceScopeFactory scopes, ILogger<OutboxProcessor<TContext>> log)
    : BackgroundService where TContext : DbContext
{
    protected override async Task ExecuteAsync(CancellationToken ct)
    {
        while (!ct.IsCancellationRequested)
        {
            using var scope = scopes.CreateScope();
            var db = scope.ServiceProvider.GetRequiredService<TContext>();
            var bus = scope.ServiceProvider.GetRequiredService<IMessageBus>();
            var batch = await db.Set<OutboxMessage>().Where(m => m.ProcessedAt == null)
                .OrderBy(m => m.OccurredAt).Take(50).ToListAsync(ct);

            foreach (var message in batch)
            {
                var routingKey = Type.GetType(message.Type)!.Name;
                await bus.PublishRawAsync(routingKey, message.Id, message.Payload, ct);
                message.ProcessedAt = DateTimeOffset.UtcNow;
            }
            await db.SaveChangesAsync(ct);
            if (batch.Count == 0) await Task.Delay(TimeSpan.FromSeconds(2), ct);
            else log.LogDebug("Outbox {Context}: published {Count} messages", typeof(TContext).Name, batch.Count);
        }
    }
}
