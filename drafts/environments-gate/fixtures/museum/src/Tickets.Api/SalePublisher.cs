using System.Text.Json;
using RabbitMQ.Client;

namespace Tickets.Api;

public class SalePublisher(IConfiguration configuration)
{
    private readonly ConnectionFactory _factory = new() { Uri = new Uri(configuration["Broker:Uri"]!) };

    public async Task PublishAsync(Ticket ticket, CancellationToken ct)
    {
        await using var connection = await _factory.CreateConnectionAsync(ct);
        await using var channel = await connection.CreateChannelAsync(cancellationToken: ct);
        await channel.BasicPublishAsync(
            exchange: "",
            routingKey: "tickets-mail",
            body: JsonSerializer.SerializeToUtf8Bytes(ticket),
            cancellationToken: ct);
    }
}
