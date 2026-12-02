using GymNet.Infrastructure;
using Microsoft.EntityFrameworkCore;

namespace GymNet.Modules.Memberships;

public class MembershipsDbContext(DbContextOptions<MembershipsDbContext> options) : DbContext(options)
{
    public DbSet<Member> Members => Set<Member>();
    public DbSet<Membership> Memberships => Set<Membership>();

    protected override void OnModelCreating(ModelBuilder b)
    {
        b.HasDefaultSchema("memberships");
        b.Entity<Member>(e =>
        {
            e.HasKey(x => x.Id);
            e.Property(x => x.Email).HasMaxLength(254);
            e.HasIndex(x => x.Email).IsUnique();
        });
        b.Entity<OutboxMessage>().ToTable("outbox");
    }
}
