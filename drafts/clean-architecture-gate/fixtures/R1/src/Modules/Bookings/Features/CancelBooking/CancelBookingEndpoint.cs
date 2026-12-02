using GymNet.BuildingBlocks.Application;
using GymNet.BuildingBlocks.Web;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Routing;

namespace GymNet.Modules.Bookings.Features.CancelBooking;

public static class CancelBookingEndpoint
{
    public static IEndpointRouteBuilder MapCancelBooking(this IEndpointRouteBuilder app)
    {
        app.MapDelete("/classes/{classId:guid}/bookings/{bookingId:guid}",
                async (Guid classId, Guid bookingId, Guid memberId, IDispatcher dispatcher, CancellationToken ct) =>
                    (await dispatcher.Send(new CancelBookingCommand(classId, bookingId, memberId), ct)).ToHttpResult())
            .RequireAuthorization()
            .WithName("CancelBooking")
            .Produces(StatusCodes.Status204NoContent)
            .ProducesProblem(StatusCodes.Status400BadRequest)
            .ProducesProblem(StatusCodes.Status403Forbidden)
            .ProducesProblem(StatusCodes.Status404NotFound)
            .ProducesProblem(StatusCodes.Status409Conflict);
        return app;
    }
}
