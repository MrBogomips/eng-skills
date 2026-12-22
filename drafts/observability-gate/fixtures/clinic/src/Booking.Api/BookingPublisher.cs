using System.Text.Json;
using RabbitMQ.Client;

namespace Booking.Api;

public class BookingPublisher(IConfiguration configuration)
{
    private readonly ConnectionFactory _factory = new() { HostName = configuration["Broker:Host"]! };

    public async Task PublishBookedAsync(Appointment appointment, CancellationToken ct)
    {
        await using var connection = await _factory.CreateConnectionAsync(ct);
        await using var channel = await connection.CreateChannelAsync(cancellationToken: ct);

        var properties = new BasicProperties { ContentType = "application/json", Persistent = true };
        await channel.BasicPublishAsync(
            exchange: "clinic",
            routingKey: "appointment.booked",
            mandatory: false,
            basicProperties: properties,
            body: JsonSerializer.SerializeToUtf8Bytes(appointment),
            cancellationToken: ct);
    }
}
