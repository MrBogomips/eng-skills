using GymNet.Infrastructure.Outbox;
using GymNet.Modules.Memberships.Domain;
using Microsoft.EntityFrameworkCore;

namespace GymNet.Modules.Memberships.Infrastructure;

public class MembershipsDbContext(DbContextOptions<MembershipsDbContext> options) : DbContext(options)
{
    public DbSet<Membership> Memberships => Set<Membership>();
    public DbSet<Member> Members => Set<Member>();

    protected override void OnModelCreating(ModelBuilder b)
    {
        b.HasDefaultSchema("memberships");
        b.Entity<Membership>(e =>
        {
            e.HasKey(x => x.Id);
            e.HasIndex(x => x.MemberId);
            e.Property<List<string>>("_coveredCategories").HasColumnName("covered_categories");
            e.Ignore(x => x.CoveredCategories);
            e.Property(x => x.Version).IsRowVersion();
        });
        b.Entity<Member>(e =>
        {
            e.HasKey(x => x.Id);
            e.HasIndex(x => x.Email).IsUnique();
        });
        b.AddOutbox();
    }
}
