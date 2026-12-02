using GymNet.Modules.Memberships.Domain;
using Microsoft.EntityFrameworkCore;

namespace GymNet.Modules.Memberships.Infrastructure;

public class MembershipRepository(MembershipsDbContext db) : IMembershipRepository
{
    public Task<Membership?> GetAsync(Guid id, CancellationToken ct) =>
        db.Memberships.SingleOrDefaultAsync(m => m.Id == id, ct);

    public async Task<IReadOnlyList<Membership>> ForMemberAsync(Guid memberId, CancellationToken ct) =>
        await db.Memberships.Where(m => m.MemberId == memberId).ToListAsync(ct);

    public void Add(Membership membership) => db.Memberships.Add(membership);
}
