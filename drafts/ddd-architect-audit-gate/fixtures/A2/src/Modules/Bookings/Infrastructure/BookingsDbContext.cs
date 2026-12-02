using GymNet.Infrastructure.Outbox;
using GymNet.Modules.Bookings.Domain;
using Microsoft.EntityFrameworkCore;

namespace GymNet.Modules.Bookings.Infrastructure;

public class BookingsDbContext(DbContextOptions<BookingsDbContext> options) : DbContext(options)
{
    public DbSet<GymClass> GymClasses => Set<GymClass>();

    protected override void OnModelCreating(ModelBuilder b)
    {
        b.HasDefaultSchema("bookings");
        b.Entity<GymClass>(e =>
        {
            e.HasKey(x => x.Id);
            e.Property(x => x.Version).IsRowVersion();
            e.OwnsMany(x => x.Bookings, bk =>
            {
                bk.ToTable("bookings");
                bk.WithOwner().HasForeignKey("GymClassId");
                bk.HasKey(x => x.Id);
            });
            e.Navigation(x => x.Bookings).UsePropertyAccessMode(PropertyAccessMode.Field);
        });
        b.AddOutbox();
    }
}
