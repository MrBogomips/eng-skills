namespace GymNet.BuildingBlocks;

public interface IUnitOfWork<TContext>
{
    Task CommitAsync(CancellationToken ct = default);
    Task<T> ExecuteInTransactionAsync<T>(Func<CancellationToken, Task<T>> work, CancellationToken ct = default);
}
