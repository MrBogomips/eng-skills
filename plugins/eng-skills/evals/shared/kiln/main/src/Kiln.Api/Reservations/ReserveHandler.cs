using Kiln.Api.Data;
using Kiln.Domain;
using Microsoft.EntityFrameworkCore;
using Npgsql;

namespace Kiln.Api.Reservations;

public sealed record Reserve(Guid FiringId, Guid MemberId, int Litres);

public sealed class ReserveHandler(KilnDb db, TimeProvider clock)
{
    public async Task<Guid> HandleAsync(Reserve command, CancellationToken ct)
    {
        var firing = await db.Firings.Include(x => x.Reservations).SingleOrDefaultAsync(x => x.Id == command.FiringId, ct)
            ?? throw new DomainException("firing_not_found");
        var reservation = firing.Reserve(command.MemberId, command.Litres, clock.GetUtcNow());
        try
        {
            await db.SaveChangesAsync(ct);
        }
        catch (DbUpdateException e) when (e.InnerException is PostgresException { SqlState: PostgresErrorCodes.UniqueViolation })
        {
            throw new DomainException("already_reserved");
        }
        return reservation.Id;
    }
}
