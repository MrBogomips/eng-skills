using System.Text.Json;
using GymNet.BuildingBlocks.Domain;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Hosting;
using Microsoft.Extensions.Logging;

namespace GymNet.Infrastructure.Outbox;

public class OutboxProcessor<TContext>(
    IServiceScopeFactory scopes, TimeProvider clock, ILogger<OutboxProcessor<TContext>> log)
    : BackgroundService where TContext : DbContext
{
    private const int BatchSize = 20;
    private const int MaxAttempts = 10;

    protected override async Task ExecuteAsync(CancellationToken ct)
    {
        using var timer = new PeriodicTimer(TimeSpan.FromSeconds(2));
        while (await timer.WaitForNextTickAsync(ct))
        {
            using var scope = scopes.CreateScope();
            var db = scope.ServiceProvider.GetRequiredService<TContext>();
            var batch = await db.Set<OutboxMessage>()
                .Where(m => m.ProcessedAt == null && m.Attempts < MaxAttempts)
                .OrderBy(m => m.StoredAt).Take(BatchSize).ToListAsync(ct);

            foreach (var message in batch)
            {
                try
                {
                    var type = Type.GetType(message.Type)!;
                    var domainEvent = JsonSerializer.Deserialize(message.Payload, type)!;
                    var handlerType = typeof(IDomainEventHandler<>).MakeGenericType(type);
                    foreach (dynamic handler in scope.ServiceProvider.GetServices(handlerType))
                        await handler.Handle((dynamic)domainEvent, ct);
                    message.ProcessedAt = clock.GetUtcNow();
                }
                catch (Exception ex)
                {
                    message.Attempts++;
                    message.LastError = ex.Message;
                    log.LogError(ex, "Outbox message {Id} ({Type}) failed", message.Id, message.Type);
                }
            }
            await db.SaveChangesAsync(ct);
        }
    }
}
