namespace Bookings.Api;

public record Tide(string Port, DateTimeOffset At, decimal Height);

public class TideClient(HttpClient http)
{
    public async Task<Tide[]> ForDayAsync(DateOnly day, CancellationToken ct) =>
        await http.GetFromJsonAsync<Tide[]>($"/tides/{day:yyyy-MM-dd}", ct) ?? [];
}
