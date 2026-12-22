using System.Security.Claims;
using Docks.Api.Application;
using Docks.Api.Data;
using Docks.Api.Security;

namespace Docks.Api.Endpoints;

public record BookRequest(string CarrierId, int Dock, DateTimeOffset Slot);
public record RescheduleRequest(DateTimeOffset Slot);

public static class AppointmentEndpoints
{
    public static void MapAppointments(this WebApplication app)
    {
        var group = app.MapGroup("/appointments");

        group.MapGet("/", (AppointmentStore store, ClaimsPrincipal user) => store.List(user))
            .RequireAuthorization(Policies.AppointmentsRead);

        group.MapGet("/{id:guid}", (Guid id, AppointmentStore store, ClaimsPrincipal user) =>
        {
            var appointment = store.Find(id);
            if (appointment is null) return Results.NotFound();
            if (user.IsInRole("carrier") && appointment.CarrierId != user.FindFirstValue("carrier_id"))
                return Results.Forbid();
            return Results.Ok(appointment);
        }).RequireAuthorization(Policies.AppointmentsRead);

        group.MapPost("/", (BookRequest body, AppointmentService service) =>
                Results.Ok(service.Book(body.CarrierId, body.Dock, body.Slot)))
            .RequireAuthorization(Policies.AppointmentsBook);

        group.MapPost("/{id:guid}/reschedule", (Guid id, RescheduleRequest body, AppointmentService service) =>
            service.Reschedule(id, body.Slot) is { } moved ? Results.Ok(moved) : Results.NotFound());

        group.MapDelete("/{id:guid}", (Guid id, AppointmentService service, ClaimsPrincipal user) =>
                service.Cancel(id, user) ? Results.NoContent() : Results.NotFound())
            .RequireAuthorization(Policies.AppointmentsCancel);

        group.MapGet("/export", (AppointmentStore store) => store.All()).RequireAuthorization();
    }
}
