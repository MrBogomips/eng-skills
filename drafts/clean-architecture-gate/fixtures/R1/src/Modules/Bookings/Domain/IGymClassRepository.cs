namespace GymNet.Modules.Bookings.Domain;

public interface IGymClassRepository
{
    Task<GymClass?> GetAsync(Guid id, CancellationToken ct);
    void Add(GymClass gymClass);
}
