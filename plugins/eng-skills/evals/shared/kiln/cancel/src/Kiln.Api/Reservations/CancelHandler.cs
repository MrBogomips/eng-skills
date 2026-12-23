using Kiln.Api.Data;
using Kiln.Domain;
using Microsoft.EntityFrameworkCore;

namespace Kiln.Api.Reservations;

public sealed record Cancel(Guid FiringId, Guid MemberId);

public sealed class CancelHandler(KilnDb db, IEventBus bus, TimeProvider clock)
{
    public async Task<int> HandleAsync(Cancel command, CancellationToken ct)
    {
        await using var transaction = await db.Database.BeginTransactionAsync(ct);
        var firing = await db.Firings.Include(x => x.Reservations).SingleOrDefaultAsync(x => x.Id == command.FiringId, ct)
            ?? throw new DomainException("firing_not_found");
        var refund = firing.Cancel(command.MemberId, clock.GetUtcNow());
        await db.SaveChangesAsync(ct);

        var free = firing.FreeLitres;
        var next = (await db.Waiting.FromSql($"""
            DELETE FROM "Waiting" WHERE "Id" = (
                SELECT "Id" FROM "Waiting" WHERE "FiringId" = {firing.Id} AND "Litres" <= {free}
                ORDER BY "Since" LIMIT 1 FOR UPDATE SKIP LOCKED)
            RETURNING *
            """).AsNoTracking().ToListAsync(ct)).SingleOrDefault();
        if (next is not null)
        {
            firing.Reserve(next.MemberId, next.Litres, clock.GetUtcNow());
            await db.SaveChangesAsync(ct);
        }
        await transaction.CommitAsync(ct);

        await bus.PublishAsync("reservation.cancelled", new { command.FiringId, command.MemberId, RefundPercent = refund }, ct);
        if (next is not null)
            await bus.PublishAsync("reservation.promoted", new { command.FiringId, next.MemberId }, ct);
        return refund;
    }
}
