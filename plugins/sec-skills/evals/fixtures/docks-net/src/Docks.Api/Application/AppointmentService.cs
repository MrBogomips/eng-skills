using System.Security.Claims;
using Docks.Api.Data;

namespace Docks.Api.Application;

public class AppointmentService(AppointmentStore store)
{
    public Appointment Book(string carrierId, int dock, DateTimeOffset slot)
    {
        var appointment = new Appointment(Guid.NewGuid(), carrierId, dock, slot);
        store.Save(appointment);
        return appointment;
    }

    public bool Cancel(Guid id, ClaimsPrincipal user)
    {
        var appointment = store.Find(id);
        if (appointment is null) return false;
        if (user.IsInRole("carrier") && appointment.CarrierId != user.FindFirstValue("carrier_id")) return false;
        store.Save(appointment with { Cancelled = true });
        return true;
    }

    public Appointment? Reschedule(Guid id, DateTimeOffset slot)
    {
        var appointment = store.Find(id);
        if (appointment is null) return null;
        var moved = appointment with { Slot = slot };
        store.Save(moved);
        return moved;
    }
}
