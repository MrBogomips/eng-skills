using Microsoft.EntityFrameworkCore;

namespace VetNet.Modules.Scheduling;

public class SchedulingDbContext(DbContextOptions<SchedulingDbContext> o) : DbContext(o)
{
    public DbSet<Appointment> Appointments => Set<Appointment>();

    protected override void OnModelCreating(ModelBuilder b)
    {
        b.HasDefaultSchema("scheduling");
        b.Entity<Appointment>(e => { e.HasKey(x => x.Id); e.Property(x => x.Version).IsRowVersion(); });
    }
}
