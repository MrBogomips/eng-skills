namespace GymNet.Modules.Memberships.Domain;

public interface IMembershipRepository
{
    Task<Membership?> GetAsync(Guid id, CancellationToken ct);
    Task<IReadOnlyList<Membership>> ForMemberAsync(Guid memberId, CancellationToken ct);
    void Add(Membership membership);
}
