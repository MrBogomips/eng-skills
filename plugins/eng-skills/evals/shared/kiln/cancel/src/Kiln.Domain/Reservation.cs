namespace Kiln.Domain;

public sealed class Reservation
{
    private Reservation() { }

    internal Reservation(Guid id, Guid firingId, Guid memberId, int litres, DateTimeOffset madeAt)
    {
        Id = id;
        FiringId = firingId;
        MemberId = memberId;
        Litres = litres;
        MadeAt = madeAt;
        Active = true;
    }

    public Guid Id { get; private set; }
    public Guid FiringId { get; private set; }
    public Guid MemberId { get; private set; }
    public int Litres { get; private set; }
    public DateTimeOffset MadeAt { get; private set; }
    public bool Active { get; private set; }

    internal void Cancel() => Active = false;
}
