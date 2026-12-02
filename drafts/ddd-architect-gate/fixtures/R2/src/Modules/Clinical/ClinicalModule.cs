using Microsoft.EntityFrameworkCore;

namespace VetNet.Modules.Clinical;

public class ClinicalDbContext(DbContextOptions<ClinicalDbContext> options) : DbContext(options)
{
    public DbSet<Patient> Patients => Set<Patient>();

    protected override void OnModelCreating(ModelBuilder b)
    {
        b.HasDefaultSchema("clinical");
        b.Entity<Patient>(e =>
        {
            e.HasKey(p => p.Id);
            e.OwnsMany(p => p.Allergies);
            e.OwnsMany(p => p.Therapies);
        });
    }
}

public static class ClinicalModule
{
    public static IServiceCollection AddClinicalModule(this IServiceCollection s, string cs) =>
        s.AddDbContext<ClinicalDbContext>(o => o.UseNpgsql(cs));

    public static void MapClinicalEndpoints(this IEndpointRouteBuilder app)
    {
        app.MapPost("/patients/{id:guid}/allergies", async (Guid id, AddAllergyRequest r, ClinicalDbContext db) =>
        {
            var p = await db.Patients.FindAsync(id);
            if (p is null) return Results.NotFound();
            p.AddAllergy(r.SubstanceCode, r.Note);
            await db.SaveChangesAsync();
            return Results.NoContent();
        });
    }
}

public record AddAllergyRequest(string SubstanceCode, string Note);
