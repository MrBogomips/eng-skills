using Microsoft.EntityFrameworkCore;

namespace VetNet.Modules.Pharmacy;

public class PharmacyDbContext(DbContextOptions<PharmacyDbContext> options) : DbContext(options)
{
    public DbSet<Drug> Drugs => Set<Drug>();
    public DbSet<ClinicStock> Stock => Set<ClinicStock>();

    protected override void OnModelCreating(ModelBuilder b)
    {
        b.HasDefaultSchema("pharmacy");
        b.Entity<Drug>().HasKey(d => d.Code);
        b.Entity<ClinicStock>(e =>
        {
            e.HasKey(s => new { s.ClinicId, s.DrugCode });
            e.Property(s => s.Version).IsRowVersion();
        });
    }
}

public static class PharmacyModule
{
    public static IServiceCollection AddPharmacyModule(this IServiceCollection s, string cs) =>
        s.AddDbContext<PharmacyDbContext>(o => o.UseNpgsql(cs));

    public static void MapPharmacyEndpoints(this IEndpointRouteBuilder app)
    {
        app.MapGet("/drugs/{code}", async (string code, PharmacyDbContext db) =>
            await db.Drugs.FindAsync(code) is { } d ? Results.Ok(d) : Results.NotFound());
    }
}
