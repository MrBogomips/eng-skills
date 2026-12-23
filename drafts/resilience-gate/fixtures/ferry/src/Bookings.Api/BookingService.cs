using Npgsql;

namespace Bookings.Api;

public record BookingRequest(Guid CrossingId, string PassengerName, string Email, string CardToken);

public record Booking(Guid Id, Guid CrossingId, string PassengerName, decimal Price);

public class BookingService(NpgsqlDataSource db, PaymentClient payments, ManifestPublisher publisher)
{
    private const decimal Price = 18.50m;

    public async Task<Booking?> BookAsync(BookingRequest request, CancellationToken ct)
    {
        await using var connection = await db.OpenConnectionAsync(ct);
        await using var transaction = await connection.BeginTransactionAsync(ct);

        await using var seat = new NpgsqlCommand(
            "update crossings set free_seats = free_seats - 1 where id = $1 and free_seats > 0", connection, transaction);
        seat.Parameters.AddWithValue(request.CrossingId);
        if (await seat.ExecuteNonQueryAsync(ct) == 0)
        {
            return null;
        }

        if (!await payments.ChargeAsync(new Charge(request.CardToken, Price), ct))
        {
            return null;
        }

        var booking = new Booking(Guid.NewGuid(), request.CrossingId, request.PassengerName, Price);
        await using var insert = new NpgsqlCommand(
            "insert into bookings (id, crossing_id, passenger_name, email, price, created_at) values ($1, $2, $3, $4, $5, now())",
            connection, transaction);
        insert.Parameters.AddWithValue(booking.Id);
        insert.Parameters.AddWithValue(booking.CrossingId);
        insert.Parameters.AddWithValue(booking.PassengerName);
        insert.Parameters.AddWithValue(request.Email);
        insert.Parameters.AddWithValue(booking.Price);
        await insert.ExecuteNonQueryAsync(ct);

        await publisher.PublishAsync(booking, ct);
        await transaction.CommitAsync(ct);
        return booking;
    }
}
