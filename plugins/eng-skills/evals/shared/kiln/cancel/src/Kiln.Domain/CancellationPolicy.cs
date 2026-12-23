namespace Kiln.Domain;

public static class CancellationPolicy
{
    /// <summary>Percentage of the deposit that comes back when a reservation is cancelled.</summary>
    public static int RefundPercent(DateTimeOffset loadsAt, DateTimeOffset cancelledAt)
    {
        var notice = loadsAt - cancelledAt;
        if (notice > TimeSpan.FromHours(48)) return 100;
        return notice >= TimeSpan.FromHours(12) ? 50 : 0;
    }
}
