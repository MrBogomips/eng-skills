using GymNet.BuildingBlocks;
using GymNet.BuildingBlocks.Messaging;
using Microsoft.EntityFrameworkCore;

namespace GymNet.Modules.Memberships;

public record PurchaseMembership(Guid MemberId, PlanType Plan, DateOnly StartDate, string[] Categories)
    : ICommand<Result<Guid>>;

public class PurchaseMembershipHandler(
    MembershipsDbContext db, IUnitOfWork<MembershipsDbContext> uow, TimeProvider clock)
    : ICommandHandler<PurchaseMembership, Result<Guid>>
{
    public async Task<Result<Guid>> Handle(PurchaseMembership cmd, CancellationToken ct)
    {
        var today = DateOnly.FromDateTime(clock.GetUtcNow().UtcDateTime);
        var hasActive = await db.Memberships.AnyAsync(m => m.MemberId == cmd.MemberId
            && m.Status == MembershipStatus.Active && m.EndDate >= today, ct);
        if (hasActive)
            return Result.Failure<Guid>(new Error("membership.already_active", "Il socio ha già un abbonamento attivo"));

        var (price, entries, endDate) = cmd.Plan switch
        {
            PlanType.Monthly => (59m, 12, cmd.StartDate.AddMonths(1)),
            PlanType.Quarterly => (159m, 36, cmd.StartDate.AddMonths(3)),
            PlanType.Annual => (549m, 150, cmd.StartDate.AddYears(1)),
            PlanType.TenEntries => (95m, 10, cmd.StartDate.AddMonths(6)),
            _ => throw new ArgumentOutOfRangeException(nameof(cmd.Plan))
        };

        var membership = new Membership(Guid.NewGuid(), cmd.MemberId, cmd.Plan, cmd.StartDate, endDate,
            price, entries, cmd.Categories);
        db.Memberships.Add(membership);
        await uow.CommitAsync(ct);
        return Result.Success(membership.Id);
    }
}
