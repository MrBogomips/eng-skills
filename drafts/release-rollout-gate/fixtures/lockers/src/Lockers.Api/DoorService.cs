using System.Security.Cryptography;
using System.Text;
using Npgsql;
using Prometheus;

namespace Lockers.Api;

public class DoorService(NpgsqlDataSource db, Flags flags)
{
    private static readonly Counter Openings =
        Metrics.CreateCounter("door_openings_total", "Doors asked to open.", "result");

    public async Task<bool> OpenAsync(Guid door, string pin, CancellationToken ct)
    {
        var opened = flags.IsOn("new-pin-check")
            ? await MatchesAsync(door, "pin_hash", Convert.ToHexStringLower(SHA256.HashData(Encoding.UTF8.GetBytes(pin))), ct)
            : await MatchesAsync(door, "pin", pin, ct);
        Openings.WithLabels(opened ? "opened" : "failed").Inc();
        return opened;
    }

    private async Task<bool> MatchesAsync(Guid door, string column, string value, CancellationToken ct)
    {
        await using var command = db.CreateCommand(
            $"update doors set opened_at = now() where id = $1 and {column} = $2");
        command.Parameters.AddWithValue(door);
        command.Parameters.AddWithValue(value);
        return await command.ExecuteNonQueryAsync(ct) == 1;
    }
}
