using Npgsql;

namespace Tickets.Api;

public record SaleRequest(string BuyerName, string Email, string CardToken, DateTimeOffset Slot);

public record Ticket(Guid Id, string BuyerName, string Email, DateTimeOffset Slot);

public class TicketService(
    NpgsqlDataSource database,
    PaymentClient payments,
    SalePublisher publisher,
    IConfiguration configuration,
    IHostEnvironment environment)
{
    public async Task<Ticket?> SellAsync(SaleRequest request, CancellationToken ct)
    {
        var capacity = int.Parse(configuration["Sales:SlotCapacity"] ?? "50");
        if (await SoldAsync(request.Slot, ct) >= capacity)
        {
            return null;
        }

        // The discount for members is on in production only.
        var price = environment.IsProduction() ? 12.00m : 15.00m;
        if (!await payments.ChargeAsync(request.CardToken, price, ct))
        {
            return null;
        }

        var ticket = new Ticket(Guid.NewGuid(), request.BuyerName, request.Email, request.Slot);
        await using var command = database.CreateCommand(
            "insert into tickets (id, buyer, email, slot) values ($1, $2, $3, $4)");
        command.Parameters.AddWithValue(ticket.Id);
        command.Parameters.AddWithValue(ticket.BuyerName);
        command.Parameters.AddWithValue(ticket.Email);
        command.Parameters.AddWithValue(ticket.Slot);
        await command.ExecuteNonQueryAsync(ct);
        await publisher.PublishAsync(ticket, ct);
        return ticket;
    }

    private async Task<long> SoldAsync(DateTimeOffset slot, CancellationToken ct)
    {
        await using var command = database.CreateCommand("select count(*) from tickets where slot = $1");
        command.Parameters.AddWithValue(slot);
        return (long)(await command.ExecuteScalarAsync(ct))!;
    }
}
