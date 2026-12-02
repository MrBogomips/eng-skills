using GymNet.BuildingBlocks;
using GymNet.BuildingBlocks.Domain;

namespace GymNet.Modules.Bookings.Domain;

public class GymClass : AggregateRoot
{
    public static readonly TimeSpan CancellationDeadline = TimeSpan.FromHours(2);

    private readonly List<Booking> _bookings = new();
    private GymClass() { }

    public GymClass(Guid id, Guid gymId, string title, string category, string room, DateTimeOffset startsAt, int capacity)
    {
        if (capacity <= 0) throw new ArgumentOutOfRangeException(nameof(capacity));
        Id = id; GymId = gymId; Title = title; Category = category.ToLowerInvariant(); Room = room;
        StartsAt = startsAt; Capacity = capacity;
    }

    public Guid Id { get; private set; }
    public Guid GymId { get; private set; }
    public string Title { get; private set; } = "";
    public string Category { get; private set; } = "";
    public string Room { get; private set; } = "";
    public DateTimeOffset StartsAt { get; private set; }
    public int Capacity { get; private set; }
    public uint Version { get; private set; }
    public IReadOnlyCollection<Booking> Bookings => _bookings;

    public int SeatsTaken => _bookings.Count(b => b.Status == BookingStatus.Confirmed);

    public Result CancelBooking(Guid bookingId, Guid memberId, DateTimeOffset now)
    {
        var booking = _bookings.SingleOrDefault(b => b.Id == bookingId && b.MemberId == memberId);
        if (booking is null) return Result.Failure(Error.NotFound("Prenotazione"));
        if (booking.Status != BookingStatus.Confirmed)
            return Result.Failure(new Error("booking.not_active", "Prenotazione non attiva"));
        if (StartsAt - now < CancellationDeadline)
            return Result.Failure(new Error("booking.too_late", "Disdetta oltre il termine di 2 ore"));

        booking.Cancel(now);
        Raise(new BookingCancelled(Id, booking.Id, memberId, now));
        return Result.Success();
    }
}
