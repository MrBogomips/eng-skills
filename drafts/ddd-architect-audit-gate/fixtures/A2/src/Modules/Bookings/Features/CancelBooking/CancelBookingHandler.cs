using GymNet.BuildingBlocks;
using GymNet.BuildingBlocks.Application;
using GymNet.Modules.Bookings.Domain;

namespace GymNet.Modules.Bookings.Features.CancelBooking;

public class CancelBookingHandler(IGymClassRepository classes, TimeProvider clock)
    : ICommandHandler<CancelBookingCommand, Result>
{
    public async Task<Result> Handle(CancelBookingCommand command, CancellationToken ct)
    {
        var gymClass = await classes.GetAsync(command.ClassId, ct);
        if (gymClass is null) return Result.Failure(Error.NotFound("Corso"));

        return gymClass.CancelBooking(command.BookingId, command.MemberId, clock.GetUtcNow());
    }
}
