using Microsoft.EntityFrameworkCore;

namespace VetNet.Modules.Pharmacy;

public class PharmacyDbContext(DbContextOptions<PharmacyDbContext> o) : DbContext(o)
{
    public DbSet<PrescriptionLine> PrescriptionLines => Set<PrescriptionLine>();

    protected override void OnModelCreating(ModelBuilder b)
    {
        b.HasDefaultSchema("pharmacy");
        b.Entity<PrescriptionLine>(e =>
        {
            e.ToTable("prescription_lines", "clinical");
            e.HasKey(x => x.Id);
        });
    }
}
