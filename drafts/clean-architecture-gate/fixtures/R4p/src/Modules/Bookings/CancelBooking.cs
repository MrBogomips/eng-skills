using GymNet.BuildingBlocks;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Logging;

namespace GymNet.Modules.Bookings;

public record CancelBooking(Guid ClassId, Guid BookingId) : ICommand<Result>;

public class CancelBookingHandler(
    BookingsDbContext db, IUnitOfWork<BookingsDbContext> uow, ICurrentUser user, TimeProvider clock,
    ILogger<CancelBookingHandler> log)
    : ICommandHandler<CancelBooking, Result>
{
    public async Task<Result> Handle(CancelBooking cmd, CancellationToken ct)
    {
        if (cmd.ClassId == Guid.Empty || cmd.BookingId == Guid.Empty)
        {
            log.LogWarning("CancelBooking rejected: invalid input {@Command}", cmd);
            return Result.Failure(new Error("validation", "Corso e prenotazione sono obbligatori"));
        }

        var gymClass = await db.GymClasses.SingleOrDefaultAsync(c => c.Id == cmd.ClassId, ct);
        var booking = gymClass?.Bookings.SingleOrDefault(b => b.Id == cmd.BookingId);
        if (gymClass is null || booking is null)
            return Result.Failure(new Error("not_found", "Prenotazione inesistente"));

        if (user.MemberId != booking.MemberId && !user.HasPermission("bookings.manage"))
        {
            log.LogWarning("CancelBooking rejected: user {UserId} cannot cancel booking {BookingId}", user.UserId, cmd.BookingId);
            return Result.Failure(new Error("forbidden", "Operazione non consentita"));
        }

        try
        {
            gymClass.Cancel(booking.Id, clock.GetUtcNow());
        }
        catch (InvalidOperationException ex)
        {
            log.LogInformation("CancelBooking rejected for booking {BookingId}: {Reason}", cmd.BookingId, ex.Message);
            return Result.Failure(new Error("booking.cancel_refused", ex.Message));
        }

        await uow.CommitAsync(ct);
        return Result.Success();
    }
}
