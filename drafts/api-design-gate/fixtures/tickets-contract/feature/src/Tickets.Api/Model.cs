namespace Tickets.Api;

public record EventDto(Guid Id, string Name, DateTimeOffset StartsAt, int SeatsLeft);

public record CreateEventRequest(string Name, string Venue, DateTimeOffset StartsAt, int Capacity);

public record PlaceOrderRequest(int Quantity, string Email);

public record OrderDto(Guid Id, Guid EventId, int Quantity, string Status);

public record PagedEvents(IReadOnlyList<EventDto> Items, int Page, int PageSize, int Total);

public class EventStore
{
    private readonly Dictionary<Guid, (EventDto Event, int Capacity)> _events = new();
    private readonly Dictionary<Guid, OrderDto> _orders = new();

    public IReadOnlyList<EventDto> All() => _events.Values.Select(e => e.Event).OrderBy(e => e.StartsAt).ToList();

    public EventDto? Find(Guid id) => _events.TryGetValue(id, out var e) ? e.Event : null;

    public EventDto Add(CreateEventRequest r)
    {
        var e = new EventDto(Guid.NewGuid(), r.Name, r.StartsAt, r.Capacity);
        _events[e.Id] = (e, r.Capacity);
        return e;
    }

    public OrderDto? Order(Guid eventId, int quantity)
    {
        var (e, capacity) = _events[eventId];
        if (e.SeatsLeft < quantity) return null;
        _events[eventId] = (e with { SeatsLeft = e.SeatsLeft - quantity }, capacity);
        var order = new OrderDto(Guid.NewGuid(), eventId, quantity, "confirmed");
        _orders[order.Id] = order;
        return order;
    }

    public OrderDto? FindOrder(Guid id) => _orders.TryGetValue(id, out var o) ? o : null;

    public void Cancel(Guid orderId)
    {
        var order = _orders[orderId];
        if (order.Status == "used") throw new InvalidOperationException("Order already used at the gate");
        _orders[orderId] = order with { Status = "cancelled" };
    }
}

public record RescheduleRequest(DateTimeOffset StartsAt);
