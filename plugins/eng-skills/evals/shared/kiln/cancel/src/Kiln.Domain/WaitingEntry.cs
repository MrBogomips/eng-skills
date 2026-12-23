namespace Kiln.Domain;

public sealed class WaitingEntry(Guid id, Guid firingId, Guid memberId, int litres, DateTimeOffset since)
{
    public Guid Id { get; private set; } = id;
    public Guid FiringId { get; private set; } = firingId;
    public Guid MemberId { get; private set; } = memberId;
    public int Litres { get; private set; } = litres;
    public DateTimeOffset Since { get; private set; } = since;
}
