using GymNet.BuildingBlocks;
using GymNet.BuildingBlocks.Messaging;

namespace GymNet.Modules.Bookings;

public class MembershipChangedConsumer(BookingsDbContext db, IUnitOfWork<BookingsDbContext> uow)
    : IIntegrationEventHandler<MembershipChanged>
{
    public async Task HandleAsync(MembershipChanged message, CancellationToken ct)
    {
        var snapshot = await db.MembershipSnapshots.FindAsync([message.MembershipId], ct);
        if (snapshot is not null && snapshot.Version >= message.Version) return;

        if (snapshot is null)
        {
            snapshot = new MembershipSnapshot { MembershipId = message.MembershipId };
            db.MembershipSnapshots.Add(snapshot);
        }
        snapshot.MemberId = message.MemberId;
        snapshot.MemberEmail = message.MemberEmail;
        snapshot.StartDate = message.StartDate;
        snapshot.EndDate = message.EndDate;
        snapshot.Categories = message.Categories.ToList();
        snapshot.RemainingEntries = message.RemainingEntries;
        snapshot.Suspended = message.Suspended;
        snapshot.Version = message.Version;
        await uow.CommitAsync(ct);
    }
}
