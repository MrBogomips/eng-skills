using GymNet.BuildingBlocks;

namespace GymNet.Modules.Bookings;

public enum BookingStatus { Confirmed, Cancelled, Attended, NoShow }

public class GymClass : Entity
{
    private readonly List<Booking> _bookings = new();
    private GymClass() { }

    public GymClass(Guid id, Guid gymId, string title, string category, string room, DateTimeOffset startsAt, int capacity)
    {
        Id = id; GymId = gymId; Title = title; Category = category; Room = room; StartsAt = startsAt; Capacity = capacity;
    }

    public Guid Id { get; private set; }
    public Guid GymId { get; private set; }
    public string Title { get; private set; } = "";
    public string Category { get; private set; } = "";
    public string Room { get; private set; } = "";
    public DateTimeOffset StartsAt { get; private set; }
    public int Capacity { get; private set; }
    public Guid? CoachId { get; private set; }
    public uint Version { get; private set; }
    public IReadOnlyCollection<Booking> Bookings => _bookings;

    public int SeatsTaken => _bookings.Count(b => b.Status == BookingStatus.Confirmed);

    public Booking Book(Guid memberId, DateTimeOffset now)
    {
        if (now >= StartsAt) throw new InvalidOperationException("Corso già iniziato");
        if (SeatsTaken >= Capacity) throw new InvalidOperationException("Corso al completo");
        if (_bookings.Any(b => b.MemberId == memberId && b.Status == BookingStatus.Confirmed))
            throw new InvalidOperationException("Socio già prenotato");
        var booking = new Booking(Guid.NewGuid(), memberId, now);
        _bookings.Add(booking);
        return booking;
    }

    public void Cancel(Guid bookingId, DateTimeOffset now)
    {
        var booking = _bookings.Single(b => b.Id == bookingId);
        if (StartsAt - now < TimeSpan.FromHours(2)) throw new InvalidOperationException("Disdetta oltre il termine");
        booking.Cancel();
    }

    public void RecordAttendance(Guid bookingId, bool attended) =>
        _bookings.Single(b => b.Id == bookingId).Close(attended);

    public void AssignCoach(Guid coachId) => CoachId = coachId;
}

public class Booking
{
    private Booking() { }
    internal Booking(Guid id, Guid memberId, DateTimeOffset bookedAt) { Id = id; MemberId = memberId; BookedAt = bookedAt; }
    public Guid Id { get; private set; }
    public Guid MemberId { get; private set; }
    public DateTimeOffset BookedAt { get; private set; }
    public BookingStatus Status { get; private set; } = BookingStatus.Confirmed;

    internal void Cancel()
    {
        if (Status != BookingStatus.Confirmed) throw new InvalidOperationException("Prenotazione non attiva");
        Status = BookingStatus.Cancelled;
    }

    internal void Close(bool attended)
    {
        if (Status != BookingStatus.Confirmed) throw new InvalidOperationException("Prenotazione non attiva");
        Status = attended ? BookingStatus.Attended : BookingStatus.NoShow;
    }
}

public class Coach
{
    private Coach() { }
    public Coach(Guid id, string fullName, IEnumerable<string> qualifications, IEnumerable<DayOfWeek> workingDays)
    {
        Id = id; FullName = fullName; Qualifications = qualifications.ToList(); WorkingDays = workingDays.ToList(); Active = true;
    }
    public Guid Id { get; private set; }
    public string FullName { get; private set; } = "";
    public List<string> Qualifications { get; private set; } = new();
    public List<DayOfWeek> WorkingDays { get; private set; } = new();
    public bool Active { get; private set; }
}
