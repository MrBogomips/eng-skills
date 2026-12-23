using Kiln.Api.Data;
using Kiln.Domain;
using Microsoft.EntityFrameworkCore;

namespace Kiln.Api.Reservations;

public sealed record CloseFiring(Guid FiringId, long CostCents);

public sealed class CloseFiringHandler(KilnDb db, IEventBus bus)
{
    public async Task HandleAsync(CloseFiring command, CancellationToken ct)
    {
        var firing = await db.Firings.Include(x => x.Reservations).SingleOrDefaultAsync(x => x.Id == command.FiringId, ct)
            ?? throw new DomainException("firing_not_found");
        var shares = firing.Close(command.CostCents);
        await db.SaveChangesAsync(ct);
        await bus.PublishAsync("firing.closed", new { firing.Id, Shares = shares }, ct);
    }
}
