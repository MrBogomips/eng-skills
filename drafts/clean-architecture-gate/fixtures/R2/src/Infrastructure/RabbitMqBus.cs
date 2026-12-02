using System.Text.Json;
using GymNet.BuildingBlocks.Messaging;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Hosting;
using RabbitMQ.Client;
using RabbitMQ.Client.Events;

namespace GymNet.Infrastructure;

public class RabbitMqBus(IConnection connection) : IMessageBus
{
    public async Task PublishAsync<T>(T message, CancellationToken ct = default) where T : IIntegrationEvent
    {
        await using var channel = await connection.CreateChannelAsync(cancellationToken: ct);
        var body = JsonSerializer.SerializeToUtf8Bytes(message);
        var props = new BasicProperties { MessageId = message.MessageId.ToString(), Persistent = true };
        await channel.BasicPublishAsync("gymnet", typeof(T).Name, false, props, body, ct);
    }

    public async Task PublishRawAsync(string routingKey, Guid messageId, string payload, CancellationToken ct = default)
    {
        await using var channel = await connection.CreateChannelAsync(cancellationToken: ct);
        var props = new BasicProperties { MessageId = messageId.ToString(), Persistent = true };
        await channel.BasicPublishAsync("gymnet", routingKey, false, props, System.Text.Encoding.UTF8.GetBytes(payload), ct);
    }
}

public class RabbitMqConsumer<T>(IConnection connection, IServiceScopeFactory scopes) : BackgroundService
    where T : IIntegrationEvent
{
    protected override async Task ExecuteAsync(CancellationToken ct)
    {
        var channel = await connection.CreateChannelAsync(cancellationToken: ct);
        var queue = $"gymnet.{typeof(T).Name}";
        var consumer = new AsyncEventingBasicConsumer(channel);
        consumer.ReceivedAsync += async (_, delivery) =>
        {
            var message = JsonSerializer.Deserialize<T>(delivery.Body.Span)!;
            using var scope = scopes.CreateScope();
            foreach (var handler in scope.ServiceProvider.GetServices<IIntegrationEventHandler<T>>())
                await handler.HandleAsync(message, ct);
            await channel.BasicAckAsync(delivery.DeliveryTag, false, ct);
        };
        await channel.BasicConsumeAsync(queue, autoAck: false, consumer, ct);
    }
}
