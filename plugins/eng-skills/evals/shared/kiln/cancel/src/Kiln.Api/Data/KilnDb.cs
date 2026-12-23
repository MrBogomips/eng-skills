using Kiln.Domain;
using Microsoft.EntityFrameworkCore;

namespace Kiln.Api.Data;

public sealed class KilnDb(DbContextOptions<KilnDb> options) : DbContext(options)
{
    public DbSet<Firing> Firings => Set<Firing>();
    public DbSet<Reservation> Reservations => Set<Reservation>();
    public DbSet<WaitingEntry> Waiting => Set<WaitingEntry>();

    protected override void OnModelCreating(ModelBuilder model)
    {
        model.Entity<Firing>(firing =>
        {
            firing.HasKey(x => x.Id);
            firing.Property(x => x.Id).ValueGeneratedNever();
            firing.HasMany(x => x.Reservations).WithOne().HasForeignKey(x => x.FiringId);
        });
        model.Entity<Reservation>(reservation =>
        {
            reservation.HasKey(x => x.Id);
            reservation.Property(x => x.Id).ValueGeneratedNever();
            // One active reservation per member and firing: the index refuses the second one.
            reservation.HasIndex(x => new { x.FiringId, x.MemberId }).IsUnique().HasFilter("\"Active\"");
        });
        model.Entity<WaitingEntry>(entry =>
        {
            entry.ToTable("Waiting");
            entry.HasKey(x => x.Id);
            entry.HasIndex(x => new { x.FiringId, x.Since });
        });
    }
}
