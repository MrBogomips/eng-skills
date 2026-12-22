using System.Security.Claims;

namespace Docks.Api.Data;

public record Appointment(Guid Id, string CarrierId, int Dock, DateTimeOffset Slot, bool Cancelled = false);

public class AppointmentStore
{
    private readonly Dictionary<Guid, Appointment> _items = [];

    public Appointment? Find(Guid id) => _items.GetValueOrDefault(id);

    public IReadOnlyList<Appointment> List(ClaimsPrincipal user) =>
        [.. _items.Values.Where(a => !user.IsInRole("carrier") || a.CarrierId == user.FindFirstValue("carrier_id"))];

    public IReadOnlyList<Appointment> All() => [.. _items.Values];

    public void Save(Appointment appointment) => _items[appointment.Id] = appointment;
}
