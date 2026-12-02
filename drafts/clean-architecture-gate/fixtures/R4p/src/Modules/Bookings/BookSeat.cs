using GymNet.BuildingBlocks;
using GymNet.BuildingBlocks.Messaging;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Logging;

namespace GymNet.Modules.Bookings;

public record BookSeat(Guid ClassId, Guid MemberId) : ICommand<Result<BookingDetailsDto>>;

public record BookingDetailsDto(Guid BookingId, Guid ClassId, string ClassTitle, string Category, string Room,
    DateTimeOffset StartsAt, string CoachName, int SeatsLeft, int RemainingEntries);

public class BookSeatHandler(
    BookingsDbContext db, BookingEligibilityService eligibility, IUnitOfWork<BookingsDbContext> uow,
    ICurrentUser user, IMessageBus bus, TimeProvider clock, ILogger<BookSeatHandler> log)
    : ICommandHandler<BookSeat, Result<BookingDetailsDto>>
{
    public async Task<Result<BookingDetailsDto>> Handle(BookSeat cmd, CancellationToken ct)
    {
        if (cmd.ClassId == Guid.Empty || cmd.MemberId == Guid.Empty)
        {
            log.LogWarning("BookSeat rejected: invalid input {@Command}", cmd);
            return Result.Failure<BookingDetailsDto>(new Error("validation", "Corso e socio sono obbligatori"));
        }
        if (user.MemberId != cmd.MemberId && !user.HasPermission("bookings.manage"))
        {
            log.LogWarning("BookSeat rejected: user {UserId} cannot book for member {MemberId}", user.UserId, cmd.MemberId);
            return Result.Failure<BookingDetailsDto>(new Error("forbidden", "Operazione non consentita"));
        }

        var gymClass = await db.GymClasses.SingleOrDefaultAsync(c => c.Id == cmd.ClassId, ct);
        if (gymClass is null)
            return Result.Failure<BookingDetailsDto>(new Error("not_found", "Corso inesistente"));

        var eligible = await eligibility.CheckAsync(cmd.MemberId, gymClass, ct);
        if (eligible.IsFailure)
        {
            log.LogInformation("BookSeat rejected for member {MemberId}: {Code}", cmd.MemberId, eligible.Error!.Code);
            return Result.Failure<BookingDetailsDto>(eligible.Error);
        }

        var booking = gymClass.Book(cmd.MemberId, clock.GetUtcNow());
        await uow.CommitAsync(ct);

        var details = await db.GymClasses.AsNoTracking()
            .Where(c => c.Id == gymClass.Id)
            .Select(c => new BookingDetailsDto(
                booking.Id, c.Id, c.Title, c.Category, c.Room, c.StartsAt,
                db.Coaches.Where(x => x.Id == c.CoachId).Select(x => x.FullName).FirstOrDefault() ?? "",
                c.Capacity - c.Bookings.Count(b => b.Status == BookingStatus.Confirmed),
                db.MembershipSnapshots.Where(s => s.MemberId == cmd.MemberId).Max(s => s.RemainingEntries)))
            .SingleAsync(ct);

        var email = await db.MembershipSnapshots.Where(s => s.MemberId == cmd.MemberId)
            .Select(s => s.MemberEmail).FirstAsync(ct);
        await bus.PublishAsync(new BookingConfirmed(Guid.NewGuid(), booking.Id, cmd.MemberId, email,
            gymClass.Title, gymClass.StartsAt), ct);

        return Result.Success(details);
    }
}
