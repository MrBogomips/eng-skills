namespace Kiln.Domain;

public enum FiringState { Open, Closed }

public sealed class Firing
{
    private readonly List<Reservation> _reservations = [];

    private Firing() { }

    public Firing(Guid id, DateTimeOffset loadsAt, int capacityLitres)
    {
        if (capacityLitres <= 0) throw new ArgumentOutOfRangeException(nameof(capacityLitres));
        Id = id;
        LoadsAt = loadsAt;
        CapacityLitres = capacityLitres;
    }

    public Guid Id { get; private set; }
    public DateTimeOffset LoadsAt { get; private set; }
    public int CapacityLitres { get; private set; }
    public FiringState State { get; private set; }
    public IReadOnlyList<Reservation> Reservations => _reservations;

    public int FreeLitres => CapacityLitres - _reservations.Where(r => r.Active).Sum(r => r.Litres);

    public Reservation Reserve(Guid memberId, int litres, DateTimeOffset now)
    {
        if (State == FiringState.Closed) throw new DomainException("firing_closed");
        if (litres <= 0) throw new DomainException("litres_not_positive");
        if (litres > FreeLitres) throw new DomainException("firing_full");
        var reservation = new Reservation(Guid.NewGuid(), Id, memberId, litres, now);
        _reservations.Add(reservation);
        return reservation;
    }

    public int Cancel(Guid memberId, DateTimeOffset now)
    {
        if (State == FiringState.Closed) throw new DomainException("firing_closed");
        var reservation = _reservations.SingleOrDefault(r => r.MemberId == memberId && r.Active)
            ?? throw new DomainException("reservation_not_found");
        reservation.Cancel();
        return CancellationPolicy.RefundPercent(LoadsAt, now);
    }

    public IReadOnlyDictionary<Guid, long> Close(long costCents)
    {
        if (State == FiringState.Closed) throw new DomainException("firing_closed");
        State = FiringState.Closed;
        return CostSplit.Split(costCents, _reservations.Where(r => r.Active).ToDictionary(r => r.MemberId, r => r.Litres));
    }
}
