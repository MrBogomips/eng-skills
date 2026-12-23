using System.Text.Json;
using RabbitMQ.Client;

namespace Kiln.Api;

public interface IEventBus
{
    Task PublishAsync(string topic, object message, CancellationToken ct);
}

public sealed class RabbitEventBus(IConnection connection) : IEventBus
{
    // camelCase names, as in contract/messages/.
    private static readonly JsonSerializerOptions Json = JsonSerializerOptions.Web;

    public async Task PublishAsync(string topic, object message, CancellationToken ct)
    {
        await using var channel = await connection.CreateChannelAsync(cancellationToken: ct);
        var body = JsonSerializer.SerializeToUtf8Bytes(message, Json);
        await channel.BasicPublishAsync("kiln", topic, body, ct);
    }
}
