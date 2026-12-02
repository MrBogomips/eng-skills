using GymNet.BuildingBlocks;
using Microsoft.EntityFrameworkCore;

namespace GymNet.Infrastructure;

public class EfUnitOfWork<TContext>(TContext db) : IUnitOfWork<TContext> where TContext : DbContext
{
    public Task CommitAsync(CancellationToken ct = default) => db.SaveChangesAsync(ct);

    public Task<T> ExecuteInTransactionAsync<T>(Func<CancellationToken, Task<T>> work, CancellationToken ct = default)
    {
        var strategy = db.Database.CreateExecutionStrategy();
        return strategy.ExecuteAsync(async () =>
        {
            await using var tx = await db.Database.BeginTransactionAsync(ct);
            var result = await work(ct);
            await db.SaveChangesAsync(ct);
            await tx.CommitAsync(ct);
            return result;
        });
    }
}
