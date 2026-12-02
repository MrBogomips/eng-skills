using GymNet.Infrastructure;
using Microsoft.EntityFrameworkCore;

namespace GymNet.Modules.Bookings;

public class MembershipSnapshot
{
    public Guid MembershipId { get; set; }
    public Guid MemberId { get; set; }
    public string MemberEmail { get; set; } = "";
    public DateOnly StartDate { get; set; }
    public DateOnly EndDate { get; set; }
    public List<string> Categories { get; set; } = new();
    public int RemainingEntries { get; set; }
    public bool Suspended { get; set; }
    public long Version { get; set; }
}

public class BookingsDbContext(DbContextOptions<BookingsDbContext> options) : DbContext(options)
{
    public DbSet<GymClass> GymClasses => Set<GymClass>();
    public DbSet<Coach> Coaches => Set<Coach>();
    public DbSet<MembershipSnapshot> MembershipSnapshots => Set<MembershipSnapshot>();

    protected override void OnModelCreating(ModelBuilder b)
    {
        b.HasDefaultSchema("bookings");
        b.Entity<GymClass>(e =>
        {
            e.HasKey(x => x.Id);
            e.Property(x => x.Version).IsRowVersion();
            e.OwnsMany(x => x.Bookings, bk => { bk.WithOwner().HasForeignKey("GymClassId"); bk.HasKey(x => x.Id); });
            e.Navigation(x => x.Bookings).UsePropertyAccessMode(PropertyAccessMode.Field);
        });
        b.Entity<Coach>().HasKey(x => x.Id);
        b.Entity<MembershipSnapshot>(e => { e.HasKey(x => x.MembershipId); e.HasIndex(x => x.MemberId); });
        b.Entity<OutboxMessage>().ToTable("outbox");
    }
}
