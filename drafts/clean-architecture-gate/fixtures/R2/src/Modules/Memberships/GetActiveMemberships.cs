using Microsoft.EntityFrameworkCore;

namespace GymNet.Modules.Memberships;

public record ActiveMembershipDto(Guid MembershipId, Guid MemberId, string MemberName, string Plan,
    DateOnly EndDate, int RemainingEntries);

public class GetActiveMembershipsQuery(MembershipsDbContext db)
{
    public Task<List<ActiveMembershipDto>> Handle(DateOnly date, CancellationToken ct) =>
        db.Memberships.AsNoTracking()
            .Where(m => m.StartDate <= date && m.EndDate >= date && m.Status != MembershipStatus.Suspended)
            .Join(db.Members, m => m.MemberId, p => p.Id, (m, p) => new ActiveMembershipDto(
                m.Id, p.Id, p.FullName, m.Plan.ToString(), m.EndDate, m.RemainingEntries))
            .OrderBy(x => x.MemberName)
            .ToListAsync(ct);
}
