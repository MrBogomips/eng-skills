namespace VetNet.BuildingBlocks;

public interface IEventBus
{
    Task Publish<T>(T message, CancellationToken ct = default);
}

public interface IRepository<T> where T : class
{
    Task<T?> GetAsync(Guid id, CancellationToken ct = default);
    Task<IReadOnlyList<T>> GetAllAsync(CancellationToken ct = default);
    void Add(T entity);
    Task SaveChangesAsync(CancellationToken ct = default);
}
