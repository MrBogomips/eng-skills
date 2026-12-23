using System.Text.Json;
using RabbitMQ.Client;

namespace Bookings.Api;

public class ManifestPublisher(IConfiguration configuration)
{
    private readonly ConnectionFactory _factory = new() { Uri = new Uri(configuration["Broker:Uri"]!) };

    public async Task PublishAsync(Booking booking, CancellationToken ct)
    {
        await using var connection = await _factory.CreateConnectionAsync(ct);
        await using var channel = await connection.CreateChannelAsync(cancellationToken: ct);
        await channel.QueueDeclareAsync("manifest", durable: true, exclusive: false, autoDelete: false, cancellationToken: ct);
        await channel.BasicPublishAsync("", "manifest", JsonSerializer.SerializeToUtf8Bytes(booking, JsonSerializerOptions.Web), ct);
    }
}
