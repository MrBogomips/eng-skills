using GymNet.BuildingBlocks;
using GymNet.BuildingBlocks.Application;

namespace GymNet.Modules.Bookings.Features.CancelBooking;

public record CancelBookingCommand(Guid ClassId, Guid BookingId, Guid MemberId) : ICommand<Result>, IAuthorizedCommand
{
    public string Permission => "bookings.manage";
    public Guid? OnBehalfOfMemberId => MemberId;
}
