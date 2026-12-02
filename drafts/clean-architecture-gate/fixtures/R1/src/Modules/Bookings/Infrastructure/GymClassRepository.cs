using GymNet.Modules.Bookings.Domain;
using Microsoft.EntityFrameworkCore;

namespace GymNet.Modules.Bookings.Infrastructure;

public class GymClassRepository(BookingsDbContext db) : IGymClassRepository
{
    public Task<GymClass?> GetAsync(Guid id, CancellationToken ct) =>
        db.GymClasses.SingleOrDefaultAsync(c => c.Id == id, ct);

    public void Add(GymClass gymClass) => db.GymClasses.Add(gymClass);
}
