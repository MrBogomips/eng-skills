namespace GymNet.Modules.Bookings.Domain;

public enum BookingStatus { Confirmed, Cancelled, Attended, NoShow }

public class Booking
{
    private Booking() { }

    internal Booking(Guid id, Guid memberId, DateTimeOffset bookedAt)
    {
        Id = id; MemberId = memberId; BookedAt = bookedAt; Status = BookingStatus.Confirmed;
    }

    public Guid Id { get; private set; }
    public Guid MemberId { get; private set; }
    public DateTimeOffset BookedAt { get; private set; }
    public DateTimeOffset? CancelledAt { get; private set; }
    public BookingStatus Status { get; private set; }

    internal void Cancel(DateTimeOffset at)
    {
        Status = BookingStatus.Cancelled;
        CancelledAt = at;
    }
}
