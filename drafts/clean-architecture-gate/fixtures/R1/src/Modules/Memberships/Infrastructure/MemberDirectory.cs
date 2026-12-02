using GymNet.Modules.Memberships.Contracts;
using Microsoft.EntityFrameworkCore;

namespace GymNet.Modules.Memberships.Infrastructure;

internal class MemberDirectory(MembershipsDbContext db) : IMemberDirectory
{
    public Task<MemberContact?> FindAsync(Guid memberId, CancellationToken ct) =>
        db.Members.AsNoTracking()
            .Where(m => m.Id == memberId)
            .Select(m => new MemberContact(m.Id, m.FullName, m.Email))
            .SingleOrDefaultAsync(ct);
}
