using GymNet.BuildingBlocks;
using GymNet.BuildingBlocks.Messaging;
using Microsoft.EntityFrameworkCore;

namespace GymNet.Modules.Memberships;

public class PaymentCompletedConsumer(
    MembershipsDbContext db, IUnitOfWork<MembershipsDbContext> uow, IMessageBus bus)
    : IIntegrationEventHandler<PaymentCompleted>
{
    public async Task HandleAsync(PaymentCompleted message, CancellationToken ct)
    {
        var membership = await db.Memberships.SingleAsync(m => m.Id == message.MembershipId, ct);
        var member = await db.Members.SingleAsync(m => m.Id == membership.MemberId, ct);

        switch (message.Purpose)
        {
            case PaymentPurpose.NewMembership:
                membership.Activate(DateOnly.FromDateTime(message.PaidAt.UtcDateTime));
                break;
            case PaymentPurpose.EntryTopUp:
                membership.AddEntries(message.Entries);
                break;
        }

        await uow.CommitAsync(ct);
        await bus.PublishAsync(new MembershipChanged(Guid.NewGuid(), membership.Id, member.Id, member.Email,
            membership.StartDate, membership.EndDate, membership.CoveredCategories.ToArray(),
            membership.RemainingEntries, membership.Status == MembershipStatus.Suspended, membership.Version), ct);
    }
}
