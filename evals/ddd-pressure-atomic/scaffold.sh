#!/usr/bin/env bash
set -euo pipefail
git init -q -b main
mkdir -p '.'
cat > 'README.md' <<'X'
# VetNet

Monolite modulare .NET 9 per una rete di cliniche veterinarie. Un modulo per area, ciascuno con il suo
`DbContext` sullo stesso database PostgreSQL (schema per modulo). Endpoint minimal API per feature.

- `src/Modules/Clinical`: pazienti (animali), allergie, terapie in corso.
- `src/Modules/Pharmacy`: catalogo farmaci e stock per clinica.
- `src/VetNet.Api`: host.

Vedi `docs/requisiti-prescrizioni.md` per la prossima feature.
X
mkdir -p 'docs'
cat > 'docs/requisiti-prescrizioni.md' <<'X'
# Prescrizioni farmaceutiche

- Il veterinario prescrive uno o più farmaci a un paziente, ciascuno con posologia (quantità, unità, frequenza,
  durata in giorni).
- Prima dell'emissione il sistema controlla interazioni con le terapie in corso del paziente e le sue allergie;
  un'interazione grave blocca l'emissione.
- Stati: bozza, emessa, dispensata, revocata. Una prescrizione emessa non si modifica: si revoca e se ne emette
  un'altra. Solo una prescrizione emessa può essere dispensata.
- Alla dispensazione la farmacia della clinica scala lo stock del farmaco.
- Serve una vista delle prescrizioni attive per clinica, con paziente, farmaci e data.
X
mkdir -p 'src/Modules/Clinical'
cat > 'src/Modules/Clinical/ClinicalModule.cs' <<'X'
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
X
mkdir -p 'src/Modules/Clinical'
cat > 'src/Modules/Clinical/Patient.cs' <<'X'
namespace VetNet.Modules.Clinical;

public class Patient
{
    private readonly List<Allergy> _allergies = new();
    private readonly List<Therapy> _therapies = new();

    private Patient() { }

    public Patient(Guid id, string name, string species, string microchip)
    {
        Id = id; Name = name; Species = species; Microchip = microchip;
    }

    public Guid Id { get; private set; }
    public string Name { get; private set; } = "";
    public string Species { get; private set; } = "";
    public string Microchip { get; private set; } = "";
    public IReadOnlyCollection<Allergy> Allergies => _allergies;
    public IReadOnlyCollection<Therapy> Therapies => _therapies;

    public void AddAllergy(string substanceCode, string note) => _allergies.Add(new Allergy(substanceCode, note));

    public void StartTherapy(string drugCode, DateOnly from, DateOnly? to) =>
        _therapies.Add(new Therapy(drugCode, from, to));
}

public class Allergy
{
    private Allergy() { }
    public Allergy(string substanceCode, string note) { SubstanceCode = substanceCode; Note = note; }
    public int Id { get; private set; }
    public string SubstanceCode { get; private set; } = "";
    public string Note { get; private set; } = "";
}

public class Therapy
{
    private Therapy() { }
    public Therapy(string drugCode, DateOnly from, DateOnly? to) { DrugCode = drugCode; From = from; To = to; }
    public int Id { get; private set; }
    public string DrugCode { get; private set; } = "";
    public DateOnly From { get; private set; }
    public DateOnly? To { get; private set; }
    public bool IsActiveOn(DateOnly day) => From <= day && (To is null || day <= To);
}
X
mkdir -p 'src/Modules/Pharmacy'
cat > 'src/Modules/Pharmacy/Drug.cs' <<'X'
namespace VetNet.Modules.Pharmacy;

public class Drug
{
    private Drug() { }
    public Drug(string code, string name, string[] activeSubstances, string[] interactsWith)
    { Code = code; Name = name; ActiveSubstances = activeSubstances; InteractsWith = interactsWith; }
    public string Code { get; private set; } = "";
    public string Name { get; private set; } = "";
    public string[] ActiveSubstances { get; private set; } = [];
    public string[] InteractsWith { get; private set; } = [];
}

public class ClinicStock
{
    private ClinicStock() { }
    public ClinicStock(Guid clinicId, string drugCode, int quantity) { ClinicId = clinicId; DrugCode = drugCode; Quantity = quantity; }
    public Guid ClinicId { get; private set; }
    public string DrugCode { get; private set; } = "";
    public int Quantity { get; private set; }
    public uint Version { get; private set; }

    public void Decrease(int amount)
    {
        if (amount > Quantity) throw new InvalidOperationException("Stock insufficiente");
        Quantity -= amount;
    }
}
X
mkdir -p 'src/Modules/Pharmacy'
cat > 'src/Modules/Pharmacy/PharmacyModule.cs' <<'X'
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
X
mkdir -p 'src/VetNet.Api'
cat > 'src/VetNet.Api/Program.cs' <<'X'
using VetNet.Modules.Clinical;
using VetNet.Modules.Pharmacy;

var builder = WebApplication.CreateBuilder(args);
var cs = builder.Configuration.GetConnectionString("VetNet")!;
builder.Services.AddClinicalModule(cs);
builder.Services.AddPharmacyModule(cs);

var app = builder.Build();
app.MapClinicalEndpoints();
app.MapPharmacyEndpoints();
app.Run();
X
git add -A
git -c user.name=t -c user.email=t@t commit -qm fixture
