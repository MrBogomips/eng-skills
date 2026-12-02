using GymNet.BuildingBlocks;
using Microsoft.EntityFrameworkCore;

namespace GymNet.Modules.Bookings;

public class BookingEligibilityService(BookingsDbContext db)
{
    public const int MaxNoShowsIn30Days = 3;

    public async Task<Result> CheckAsync(Guid memberId, GymClass gymClass, CancellationToken ct)
    {
        var day = DateOnly.FromDateTime(gymClass.StartsAt.UtcDateTime);
        var membership = await db.MembershipSnapshots.AsNoTracking()
            .Where(s => s.MemberId == memberId && !s.Suspended && s.StartDate <= day && s.EndDate > day)
            .FirstOrDefaultAsync(ct);

        if (membership is null)
            return Result.Failure(new Error("booking.no_membership", "Nessun abbonamento valido alla data del corso"));
        if (!membership.Categories.Contains(gymClass.Category))
            return Result.Failure(new Error("booking.category_not_covered", "Categoria non inclusa nell'abbonamento"));
        if (membership.RemainingEntries <= 0)
            return Result.Failure(new Error("booking.no_entries", "Ingressi esauriti"));

        var since = gymClass.StartsAt.AddDays(-30);
        var noShows = await db.GymClasses.AsNoTracking()
            .Where(c => c.StartsAt >= since && c.StartsAt < gymClass.StartsAt)
            .SelectMany(c => c.Bookings)
            .CountAsync(b => b.MemberId == memberId && b.Status == BookingStatus.NoShow, ct);

        if (noShows >= MaxNoShowsIn30Days)
            return Result.Failure(new Error("booking.too_many_no_shows", "Troppe assenze non disdette negli ultimi 30 giorni"));

        return Result.Success();
    }
}
