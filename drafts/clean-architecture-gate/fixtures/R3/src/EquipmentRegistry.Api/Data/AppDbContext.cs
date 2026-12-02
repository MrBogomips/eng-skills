using EquipmentRegistry.Api.Models;
using Microsoft.EntityFrameworkCore;

namespace EquipmentRegistry.Api.Data;

public class AppDbContext(DbContextOptions<AppDbContext> options) : DbContext(options)
{
    public DbSet<Equipment> Equipment => Set<Equipment>();
    public DbSet<MaintenanceTicket> Tickets => Set<MaintenanceTicket>();
    public DbSet<Technician> Technicians => Set<Technician>();

    protected override void OnModelCreating(ModelBuilder b)
    {
        b.Entity<Equipment>().HasIndex(e => e.SerialNumber).IsUnique();
        b.Entity<MaintenanceTicket>().HasOne(t => t.Equipment).WithMany(e => e.Tickets).HasForeignKey(t => t.EquipmentId);
    }
}
