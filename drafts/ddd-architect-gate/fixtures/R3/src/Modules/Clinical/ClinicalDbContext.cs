using Microsoft.EntityFrameworkCore;

namespace VetNet.Modules.Clinical;

public class ClinicalDbContext(DbContextOptions<ClinicalDbContext> o) : DbContext(o)
{
    public DbSet<Patient> Patients => Set<Patient>();
    public DbSet<Visit> Visits => Set<Visit>();
    public DbSet<VaccinationRecord> VaccinationRecords => Set<VaccinationRecord>();
    public DbSet<Prescription> Prescriptions => Set<Prescription>();

    protected override void OnModelCreating(ModelBuilder b)
    {
        b.HasDefaultSchema("clinical");
        b.Entity<Patient>(e => { e.HasKey(x => x.Id); e.Property(x => x.Version).IsRowVersion(); });
        b.Entity<Visit>(e =>
        {
            e.HasKey(x => x.Id);
            e.Property(x => x.Version).IsRowVersion();
            e.HasOne(x => x.Patient).WithMany().HasForeignKey("PatientId");
            e.OwnsMany(x => x.Diagnoses);
        });
        b.Entity<VaccinationRecord>(e =>
        {
            e.HasKey(x => x.Id);
            e.Property(x => x.Version).IsRowVersion();
            e.OwnsMany(x => x.Doses);
        });
        b.Entity<Prescription>(e => { e.HasKey(x => x.Id); e.Property(x => x.Version).IsRowVersion(); });
    }
}
