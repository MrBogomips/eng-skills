using Npgsql;

namespace Bookings.Api;

public record Crossing(Guid Id, string From, string To, DateTime DepartsAt, int FreeSeats);

public record CrossingDay(IReadOnlyList<Crossing> Crossings, IReadOnlyList<Tide> Tides);

public class CrossingQuery(NpgsqlDataSource db, TideClient tides)
{
    public async Task<CrossingDay> ForDayAsync(DateOnly day, CancellationToken ct)
    {
        var heights = await tides.ForDayAsync(day, ct);

        await using var command = db.CreateCommand(
            "select id, port_from, port_to, departs_at, free_seats from crossings where departs_at::date = $1 order by departs_at");
        command.Parameters.AddWithValue(day);

        var crossings = new List<Crossing>();
        await using var reader = await command.ExecuteReaderAsync(ct);
        while (await reader.ReadAsync(ct))
        {
            crossings.Add(new Crossing(reader.GetGuid(0), reader.GetString(1), reader.GetString(2),
                reader.GetDateTime(3), reader.GetInt32(4)));
        }

        return new CrossingDay(crossings, heights);
    }
}
