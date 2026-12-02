#!/usr/bin/env bash
set -euo pipefail
git init -q -b main
mkdir -p '.'
cat > 'README.md' <<'X'
# Registro manutenzioni attrezzature

Web API .NET 10 che tiene il registro delle attrezzature delle palestre della rete (tapis roulant, bike,
macchine isotoniche, rack), dei ticket di manutenzione e dei tecnici. PostgreSQL con EF Core; i report
mensili per le sedi sono esportati in CSV o PDF.

Avvio: `dotnet run --project src/EquipmentRegistry.Api` con la stringa di connessione `Registry` e la sezione
`Mail` in `appsettings.json`.
X
mkdir -p 'src/EquipmentRegistry.Api'
cat > 'src/EquipmentRegistry.Api/Program.cs' <<'X'
using EquipmentRegistry.Api.Data;
using EquipmentRegistry.Api.Reports;
using EquipmentRegistry.Api.Services;
using Microsoft.EntityFrameworkCore;
using Npgsql;

var builder = WebApplication.CreateBuilder(args);

builder.Services.AddControllers();
builder.Services.AddDbContext<AppDbContext>(o => o.UseNpgsql(builder.Configuration.GetConnectionString("Registry")));
builder.Services.AddKeyedSingleton("archive", (_, _) =>
    NpgsqlDataSource.Create(builder.Configuration.GetConnectionString("Archive")!));

builder.Services.AddScoped<ITicketService, TicketService>();
builder.Services.AddScoped<IEquipmentStore, EfEquipmentStore>();
builder.Services.AddKeyedScoped<IEquipmentStore, ArchivedEquipmentStore>("archive");
builder.Services.AddSingleton<ReportExporter>(_ =>
    builder.Configuration["Reports:Format"] == "pdf" ? new PdfReportExporter() : new ReportExporter());
builder.Services.AddScoped<MonthlyReportJob>();
builder.Services.AddHostedService<MaintenanceScheduler>();

var app = builder.Build();
app.MapControllers();
app.MapPost("/api/reports/{year:int}/{month:int}", async (int year, int month, MonthlyReportJob job, CancellationToken ct) =>
    Results.Ok(new { path = await job.RunAsync(new DateOnly(year, month, 1), ct) }));
app.Run();
X
mkdir -p 'src/EquipmentRegistry.Api/Controllers'
cat > 'src/EquipmentRegistry.Api/Controllers/EquipmentController.cs' <<'X'
using EquipmentRegistry.Api.Data;
using EquipmentRegistry.Api.Models;
using Microsoft.AspNetCore.Mvc;
using Microsoft.EntityFrameworkCore;

namespace EquipmentRegistry.Api.Controllers;

public record EquipmentRequest(int GymId, string SerialNumber, string Model, EquipmentType Type, DateOnly InstalledOn);

public record EquipmentDto(int Id, string SerialNumber, string Model, string Type, DateOnly? LastServiceOn,
    DateOnly NextServiceDue, bool Overdue, int OpenTickets);

[ApiController]
[Route("api/gyms/{gymId:int}/equipment")]
public class EquipmentController(AppDbContext db, ILogger<EquipmentController> log) : ControllerBase
{
    [HttpGet]
    public async Task<ActionResult<List<EquipmentDto>>> List(int gymId, CancellationToken ct)
    {
        var today = DateOnly.FromDateTime(DateTime.UtcNow);
        var items = await db.Equipment.AsNoTracking()
            .Where(e => e.GymId == gymId && !e.Decommissioned)
            .Include(e => e.Tickets)
            .ToListAsync(ct);

        var result = new List<EquipmentDto>();
        foreach (var e in items)
        {
            var intervalDays = e.Type switch
            {
                EquipmentType.Treadmill => 30,
                EquipmentType.Bike => 60,
                EquipmentType.Elliptical => 45,
                EquipmentType.WeightMachine => 90,
                EquipmentType.Rack => 180,
                _ => 90
            };
            var due = (e.LastServiceOn ?? e.InstalledOn).AddDays(intervalDays);
            result.Add(new EquipmentDto(e.Id, e.SerialNumber, e.Model, e.Type.ToString(), e.LastServiceOn, due,
                due < today, e.Tickets.Count(t => t.Status != TicketStatus.Closed)));
        }
        return result.OrderBy(r => r.NextServiceDue).ToList();
    }

    [HttpPost]
    public async Task<IActionResult> Create(int gymId, EquipmentRequest request, CancellationToken ct)
    {
        if (string.IsNullOrWhiteSpace(request.SerialNumber))
            return BadRequest("Numero di serie obbligatorio");
        if (await db.Equipment.AnyAsync(e => e.SerialNumber == request.SerialNumber, ct))
            return Conflict("Numero di serie già registrato");
        if (request.InstalledOn > DateOnly.FromDateTime(DateTime.UtcNow))
            return BadRequest("Data di installazione nel futuro");

        var equipment = new Equipment
        {
            GymId = gymId,
            SerialNumber = request.SerialNumber.Trim().ToUpperInvariant(),
            Model = request.Model,
            Type = request.Type,
            InstalledOn = request.InstalledOn
        };
        db.Equipment.Add(equipment);
        await db.SaveChangesAsync(ct);
        log.LogInformation("Equipment {Serial} registered at gym {Gym}", equipment.SerialNumber, gymId);
        return CreatedAtAction(nameof(List), new { gymId }, new { equipment.Id });
    }

    [HttpPost("{id:int}/decommission")]
    public async Task<IActionResult> Decommission(int gymId, int id, CancellationToken ct)
    {
        var equipment = await db.Equipment.Include(e => e.Tickets)
            .SingleOrDefaultAsync(e => e.Id == id && e.GymId == gymId, ct);
        if (equipment is null) return NotFound();
        if (equipment.Tickets.Any(t => t.Status == TicketStatus.Assigned))
            return Conflict("Intervento in corso: chiudere prima il ticket assegnato");

        foreach (var ticket in equipment.Tickets.Where(t => t.Status == TicketStatus.Open))
        {
            ticket.Status = TicketStatus.Closed;
            ticket.ClosedAt = DateTimeOffset.UtcNow;
        }
        equipment.Decommissioned = true;
        await db.SaveChangesAsync(ct);
        return NoContent();
    }
}
X
mkdir -p 'src/EquipmentRegistry.Api/Controllers'
cat > 'src/EquipmentRegistry.Api/Controllers/TicketsController.cs' <<'X'
using EquipmentRegistry.Api.Models;
using EquipmentRegistry.Api.Services;
using Microsoft.AspNetCore.Mvc;

namespace EquipmentRegistry.Api.Controllers;

public record AssignRequest(int TechnicianId);

[ApiController]
[Route("api/equipment/{equipmentId:int}/tickets")]
public class TicketsController(ITicketService tickets) : ControllerBase
{
    [HttpPost]
    public async Task<IActionResult> Open(MaintenanceTicket ticket, CancellationToken ct)
    {
        var id = await tickets.OpenAsync(ticket, ct);
        return CreatedAtAction(nameof(Get), new { equipmentId = ticket.EquipmentId, id }, new { id });
    }

    [HttpGet("{id:int}")]
    public async Task<ActionResult<MaintenanceTicket>> Get(int equipmentId, int id, CancellationToken ct) =>
        await tickets.GetAsync(equipmentId, id, ct) is { } ticket ? ticket : NotFound();

    [HttpPost("{id:int}/assign")]
    public async Task<IActionResult> Assign(int id, AssignRequest request, CancellationToken ct)
    {
        await tickets.AssignAsync(id, request.TechnicianId, ct);
        return NoContent();
    }

    [HttpPost("{id:int}/close")]
    public async Task<IActionResult> Close(int id, CancellationToken ct)
    {
        await tickets.CloseAsync(id, ct);
        return NoContent();
    }
}
X
mkdir -p 'src/EquipmentRegistry.Api/Data'
cat > 'src/EquipmentRegistry.Api/Data/AppDbContext.cs' <<'X'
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
X
mkdir -p 'src/EquipmentRegistry.Api/Models'
cat > 'src/EquipmentRegistry.Api/Models/Equipment.cs' <<'X'
namespace EquipmentRegistry.Api.Models;

public enum EquipmentType { Treadmill, Bike, Elliptical, WeightMachine, Rack }

public class Equipment
{
    public int Id { get; set; }
    public int GymId { get; set; }
    public string SerialNumber { get; set; } = "";
    public string Model { get; set; } = "";
    public EquipmentType Type { get; set; }
    public DateOnly InstalledOn { get; set; }
    public DateOnly? LastServiceOn { get; set; }
    public int UsageHours { get; set; }
    public bool Decommissioned { get; set; }
    public List<MaintenanceTicket> Tickets { get; set; } = new();
}
X
mkdir -p 'src/EquipmentRegistry.Api/Models'
cat > 'src/EquipmentRegistry.Api/Models/MaintenanceTicket.cs' <<'X'
using System.ComponentModel.DataAnnotations.Schema;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Mvc;
using Microsoft.AspNetCore.Mvc.ModelBinding;

namespace EquipmentRegistry.Api.Models;

public enum TicketPriority { Low, Normal, High, Blocking }

public enum TicketStatus { Open, Assigned, Closed }

public class MaintenanceTicket
{
    [BindNever] public int Id { get; set; }
    [FromRoute(Name = "equipmentId")] public int EquipmentId { get; set; }
    [FromForm] public string Description { get; set; } = "";
    [FromForm] public TicketPriority Priority { get; set; }
    [BindNever] public TicketStatus Status { get; set; }
    [BindNever] public int? TechnicianId { get; set; }
    [BindNever] public DateTimeOffset OpenedAt { get; set; }
    [BindNever] public DateTimeOffset? ClosedAt { get; set; }
    public string? PhotoPath { get; set; }

    [NotMapped, FromForm] public IFormFile? Photo { get; set; }

    public Equipment? Equipment { get; set; }
}

public static class TicketPriorityExtensions
{
    public static int SlaHours(this TicketPriority priority) => priority switch
    {
        TicketPriority.Blocking => 4,
        TicketPriority.High => 24,
        TicketPriority.Normal => 72,
        TicketPriority.Low => 168,
        _ => throw new ArgumentOutOfRangeException(nameof(priority))
    };
}
X
mkdir -p 'src/EquipmentRegistry.Api/Models'
cat > 'src/EquipmentRegistry.Api/Models/Technician.cs' <<'X'
namespace EquipmentRegistry.Api.Models;

public class Technician
{
    public int Id { get; set; }
    public string FullName { get; set; } = "";
    public string Email { get; set; } = "";
    public string Phone { get; set; } = "";
    public bool External { get; set; }
}
X
mkdir -p 'src/EquipmentRegistry.Api/Reports'
cat > 'src/EquipmentRegistry.Api/Reports/MonthlyReportJob.cs' <<'X'
using EquipmentRegistry.Api.Services;

namespace EquipmentRegistry.Api.Reports;

public class MonthlyReportJob(
    IEquipmentStore store,
    [FromKeyedServices("archive")] IEquipmentStore archive,
    ReportExporter exporter,
    IConfiguration config)
{
    public async Task<string> RunAsync(DateOnly month, CancellationToken ct)
    {
        var path = Path.Combine(config["Reports:Folder"]!, $"manutenzioni-{month:yyyy-MM}.{exporter.FileExtension}");
        await using var file = File.Create(path);
        exporter.Begin(file, $"Manutenzioni {month:MM/yyyy}");

        foreach (var gymId in await store.ListGymsAsync(ct))
        {
            var stats = await store.GetMonthlyStatsAsync(gymId, month, ct);
            exporter.AppendSection($"Sede {gymId}", stats
                .Select(s => new[] { s.Model, s.Tickets.ToString(), s.AvgHoursToClose.ToString("F1") }).ToList());

            var retired = await archive.ListDecommissionedAsync(gymId, ct);
            if (retired.Count > 0)
                exporter.AppendSection($"Sede {gymId} - dismesse", retired
                    .Select(e => new[] { e.SerialNumber, e.Model, e.Type.ToString() }).ToList());
        }

        exporter.End();
        return path;
    }
}
X
mkdir -p 'src/EquipmentRegistry.Api/Reports'
cat > 'src/EquipmentRegistry.Api/Reports/ReportExporter.cs' <<'X'
using System.Text;
using QuestPDF.Fluent;

namespace EquipmentRegistry.Api.Reports;

public class ReportExporter
{
    private StreamWriter? _writer;

    public virtual string FileExtension => "csv";

    public virtual void Begin(Stream output, string title)
    {
        _writer = new StreamWriter(output, Encoding.UTF8, leaveOpen: true);
        _writer.WriteLine($"# {title}");
    }

    public virtual void AppendSection(string heading, IReadOnlyList<string[]> rows)
    {
        _writer!.WriteLine();
        _writer.WriteLine($"## {heading}");
        foreach (var row in rows) _writer.WriteLine(string.Join(';', row));
    }

    public virtual void End() => _writer?.Flush();
}

public class PdfReportExporter : ReportExporter
{
    private Stream? _output;
    private string _title = "";

    public override string FileExtension => "pdf";

    public override void Begin(Stream output, string title) { _output = output; _title = title; }

    public override void AppendSection(string heading, IReadOnlyList<string[]> rows) =>
        throw new NotSupportedException("Il PDF si genera in un solo passaggio con Render");

    public void Render(IReadOnlyDictionary<string, IReadOnlyList<string[]>> sections) =>
        Document.Create(doc => doc.Page(page =>
        {
            page.Header().Text(_title).Bold();
            page.Content().Column(col =>
            {
                foreach (var (heading, rows) in sections)
                {
                    col.Item().Text(heading).SemiBold();
                    foreach (var row in rows) col.Item().Text(string.Join("  ", row));
                }
            });
        })).GeneratePdf(_output!);

    public override void End() => _output?.Flush();
}
X
mkdir -p 'src/EquipmentRegistry.Api/Services'
cat > 'src/EquipmentRegistry.Api/Services/EquipmentStore.cs' <<'X'
using Dapper;
using EquipmentRegistry.Api.Data;
using EquipmentRegistry.Api.Models;
using Microsoft.EntityFrameworkCore;
using Npgsql;

namespace EquipmentRegistry.Api.Services;

public record MonthlyStats(int GymId, string Model, int Tickets, double AvgHoursToClose);

public interface IEquipmentStore
{
    Task<Equipment?> GetEquipmentAsync(int id, CancellationToken ct);
    Task<List<Equipment>> ListEquipmentAsync(int gymId, CancellationToken ct);
    Task<List<Equipment>> ListDecommissionedAsync(int gymId, CancellationToken ct);
    Task<List<int>> ListGymsAsync(CancellationToken ct);
    Task AddEquipmentAsync(Equipment equipment, CancellationToken ct);
    Task UpdateEquipmentAsync(Equipment equipment, CancellationToken ct);
    Task<List<MaintenanceTicket>> ListOpenTicketsAsync(int equipmentId, CancellationToken ct);
    Task AddTicketAsync(MaintenanceTicket ticket, CancellationToken ct);
    Task CloseTicketAsync(int ticketId, CancellationToken ct);
    Task<List<Technician>> ListTechniciansAsync(CancellationToken ct);
    Task AssignTechnicianAsync(int ticketId, int technicianId, CancellationToken ct);
    Task<List<MonthlyStats>> GetMonthlyStatsAsync(int gymId, DateOnly month, CancellationToken ct);
}

public class EfEquipmentStore(AppDbContext db) : IEquipmentStore
{
    public Task<Equipment?> GetEquipmentAsync(int id, CancellationToken ct) => db.Equipment.FindAsync([id], ct).AsTask();
    public Task<List<Equipment>> ListEquipmentAsync(int gymId, CancellationToken ct) =>
        db.Equipment.Where(e => e.GymId == gymId && !e.Decommissioned).ToListAsync(ct);
    public Task<List<Equipment>> ListDecommissionedAsync(int gymId, CancellationToken ct) =>
        db.Equipment.Where(e => e.GymId == gymId && e.Decommissioned).ToListAsync(ct);
    public Task<List<int>> ListGymsAsync(CancellationToken ct) => db.Equipment.Select(e => e.GymId).Distinct().ToListAsync(ct);
    public async Task AddEquipmentAsync(Equipment equipment, CancellationToken ct) { db.Equipment.Add(equipment); await db.SaveChangesAsync(ct); }
    public async Task UpdateEquipmentAsync(Equipment equipment, CancellationToken ct) { db.Equipment.Update(equipment); await db.SaveChangesAsync(ct); }
    public Task<List<MaintenanceTicket>> ListOpenTicketsAsync(int equipmentId, CancellationToken ct) =>
        db.Tickets.Where(t => t.EquipmentId == equipmentId && t.Status != TicketStatus.Closed).ToListAsync(ct);
    public async Task AddTicketAsync(MaintenanceTicket ticket, CancellationToken ct) { db.Tickets.Add(ticket); await db.SaveChangesAsync(ct); }
    public Task CloseTicketAsync(int ticketId, CancellationToken ct) =>
        db.Tickets.Where(t => t.Id == ticketId).ExecuteUpdateAsync(s => s
            .SetProperty(t => t.Status, TicketStatus.Closed).SetProperty(t => t.ClosedAt, DateTimeOffset.UtcNow), ct);
    public Task<List<Technician>> ListTechniciansAsync(CancellationToken ct) => db.Technicians.OrderBy(t => t.FullName).ToListAsync(ct);
    public Task AssignTechnicianAsync(int ticketId, int technicianId, CancellationToken ct) =>
        db.Tickets.Where(t => t.Id == ticketId).ExecuteUpdateAsync(s => s
            .SetProperty(t => t.TechnicianId, technicianId).SetProperty(t => t.Status, TicketStatus.Assigned), ct);
    public Task<List<MonthlyStats>> GetMonthlyStatsAsync(int gymId, DateOnly month, CancellationToken ct)
    {
        var from = month.ToDateTime(TimeOnly.MinValue);
        var to = from.AddMonths(1);
        return db.Tickets.Where(t => t.Equipment!.GymId == gymId && t.ClosedAt >= from && t.ClosedAt < to)
            .GroupBy(t => t.Equipment!.Model)
            .Select(g => new MonthlyStats(gymId, g.Key, g.Count(),
                g.Average(t => (t.ClosedAt!.Value - t.OpenedAt).TotalHours)))
            .ToListAsync(ct);
    }
}

public class ArchivedEquipmentStore([FromKeyedServices("archive")] NpgsqlDataSource archive) : IEquipmentStore
{
    private async Task<List<T>> QueryAsync<T>(string sql, object? args, CancellationToken ct)
    {
        await using var connection = await archive.OpenConnectionAsync(ct);
        return (await connection.QueryAsync<T>(new CommandDefinition(sql, args, cancellationToken: ct))).ToList();
    }

    public async Task<Equipment?> GetEquipmentAsync(int id, CancellationToken ct) =>
        (await QueryAsync<Equipment>("""SELECT * FROM archive."Equipment" WHERE "Id" = @id""", new { id }, ct)).SingleOrDefault();
    public Task<List<Equipment>> ListEquipmentAsync(int gymId, CancellationToken ct) => ListDecommissionedAsync(gymId, ct);
    public Task<List<Equipment>> ListDecommissionedAsync(int gymId, CancellationToken ct) =>
        QueryAsync<Equipment>("""SELECT * FROM archive."Equipment" WHERE "GymId" = @gymId""", new { gymId }, ct);
    public Task<List<int>> ListGymsAsync(CancellationToken ct) =>
        QueryAsync<int>("""SELECT DISTINCT "GymId" FROM archive."Equipment" """, null, ct);
    public Task AddEquipmentAsync(Equipment equipment, CancellationToken ct) => throw new NotImplementedException();
    public Task UpdateEquipmentAsync(Equipment equipment, CancellationToken ct) => throw new NotImplementedException();
    public Task<List<MaintenanceTicket>> ListOpenTicketsAsync(int equipmentId, CancellationToken ct) => throw new NotImplementedException();
    public Task AddTicketAsync(MaintenanceTicket ticket, CancellationToken ct) => throw new NotImplementedException();
    public Task CloseTicketAsync(int ticketId, CancellationToken ct) => throw new NotImplementedException();
    public Task<List<Technician>> ListTechniciansAsync(CancellationToken ct) => throw new NotImplementedException();
    public Task AssignTechnicianAsync(int ticketId, int technicianId, CancellationToken ct) => throw new NotImplementedException();
    public Task<List<MonthlyStats>> GetMonthlyStatsAsync(int gymId, DateOnly month, CancellationToken ct) =>
        QueryAsync<MonthlyStats>("""SELECT * FROM archive.monthly_stats WHERE "GymId" = @gymId AND "Month" = @month""",
            new { gymId, month }, ct);
}
X
mkdir -p 'src/EquipmentRegistry.Api/Services'
cat > 'src/EquipmentRegistry.Api/Services/MaintenanceScheduler.cs' <<'X'
using EquipmentRegistry.Api.Models;

namespace EquipmentRegistry.Api.Services;

public class MaintenanceScheduler(IServiceScopeFactory scopes, ILogger<MaintenanceScheduler> log) : BackgroundService
{
    protected override async Task ExecuteAsync(CancellationToken ct)
    {
        using var timer = new PeriodicTimer(TimeSpan.FromHours(24));
        do
        {
            using var scope = scopes.CreateScope();
            var store = scope.ServiceProvider.GetRequiredService<IEquipmentStore>();
            var today = DateOnly.FromDateTime(DateTime.UtcNow);

            foreach (var gymId in await store.ListGymsAsync(ct))
            foreach (var equipment in await store.ListEquipmentAsync(gymId, ct))
            {
                var intervalDays = equipment.Type switch
                {
                    EquipmentType.Treadmill => 30,
                    EquipmentType.Bike => 60,
                    EquipmentType.Elliptical => 60,
                    EquipmentType.WeightMachine => 90,
                    EquipmentType.Rack => 180,
                    _ => throw new ArgumentOutOfRangeException(nameof(equipment.Type))
                };
                var due = (equipment.LastServiceOn ?? equipment.InstalledOn).AddDays(intervalDays);
                if (due > today) continue;
                if ((await store.ListOpenTicketsAsync(equipment.Id, ct)).Count > 0) continue;

                await store.AddTicketAsync(new MaintenanceTicket
                {
                    EquipmentId = equipment.Id,
                    Description = $"Manutenzione programmata ({intervalDays} giorni)",
                    Priority = TicketPriority.Normal,
                    Status = TicketStatus.Open,
                    OpenedAt = DateTimeOffset.UtcNow
                }, ct);
                log.LogInformation("Scheduled maintenance opened for {Serial}", equipment.SerialNumber);
            }
        } while (await timer.WaitForNextTickAsync(ct));
    }
}
X
mkdir -p 'src/EquipmentRegistry.Api/Services'
cat > 'src/EquipmentRegistry.Api/Services/SmtpMailer.cs' <<'X'
using System.Net;
using System.Net.Mail;

namespace EquipmentRegistry.Api.Services;

public class SmtpMailer(string host, int port, string from, string user, string password)
{
    public async Task SendAsync(string to, string subject, string body, CancellationToken ct)
    {
        using var client = new SmtpClient(host, port) { EnableSsl = true, Credentials = new NetworkCredential(user, password) };
        using var message = new MailMessage(from, to, subject, body);
        await client.SendMailAsync(message, ct);
    }
}
X
mkdir -p 'src/EquipmentRegistry.Api/Services'
cat > 'src/EquipmentRegistry.Api/Services/TicketService.cs' <<'X'
using Dapper;
using EquipmentRegistry.Api.Models;
using Npgsql;

namespace EquipmentRegistry.Api.Services;

public interface ITicketService
{
    Task<int> OpenAsync(MaintenanceTicket ticket, CancellationToken ct);
    Task<MaintenanceTicket?> GetAsync(int equipmentId, int id, CancellationToken ct);
    Task AssignAsync(int ticketId, int technicianId, CancellationToken ct);
    Task CloseAsync(int ticketId, CancellationToken ct);
}

public class TicketService(IConfiguration config, IWebHostEnvironment env) : ITicketService
{
    private readonly string _connectionString = config.GetConnectionString("Registry")!;

    private SmtpMailer CreateMailer() => new(config["Mail:Host"]!, int.Parse(config["Mail:Port"]!),
        config["Mail:From"]!, config["Mail:User"]!, config["Mail:Password"]!);

    public async Task<int> OpenAsync(MaintenanceTicket ticket, CancellationToken ct)
    {
        if (ticket.Photo is { Length: > 0 })
        {
            var path = Path.Combine(env.ContentRootPath, "uploads", $"{Guid.NewGuid()}{Path.GetExtension(ticket.Photo.FileName)}");
            await using var file = File.Create(path);
            await ticket.Photo.CopyToAsync(file, ct);
            ticket.PhotoPath = path;
        }

        await using var connection = new NpgsqlConnection(_connectionString);
        var id = await connection.ExecuteScalarAsync<int>(new CommandDefinition(
            """
            INSERT INTO "Tickets" ("EquipmentId", "Description", "Priority", "Status", "OpenedAt", "PhotoPath")
            VALUES (@EquipmentId, @Description, @Priority, 0, now(), @PhotoPath) RETURNING "Id"
            """, ticket, cancellationToken: ct));

        if (ticket.Priority == TicketPriority.Blocking)
            await CreateMailer().SendAsync(config["Mail:OnCall"]!, $"Ticket bloccante #{id}",
                $"Attrezzatura {ticket.EquipmentId}: {ticket.Description}. Intervento entro {ticket.Priority.SlaHours()} ore.", ct);
        return id;
    }

    public async Task<MaintenanceTicket?> GetAsync(int equipmentId, int id, CancellationToken ct)
    {
        await using var connection = new NpgsqlConnection(_connectionString);
        return await connection.QuerySingleOrDefaultAsync<MaintenanceTicket>(new CommandDefinition(
            """SELECT * FROM "Tickets" WHERE "Id" = @id AND "EquipmentId" = @equipmentId""",
            new { id, equipmentId }, cancellationToken: ct));
    }

    public async Task AssignAsync(int ticketId, int technicianId, CancellationToken ct)
    {
        await using var connection = new NpgsqlConnection(_connectionString);
        await connection.ExecuteAsync(new CommandDefinition(
            """UPDATE "Tickets" SET "TechnicianId" = @technicianId, "Status" = 1 WHERE "Id" = @ticketId""",
            new { ticketId, technicianId }, cancellationToken: ct));
        var email = await connection.ExecuteScalarAsync<string>(new CommandDefinition(
            """SELECT "Email" FROM "Technicians" WHERE "Id" = @technicianId""", new { technicianId }, cancellationToken: ct));
        await CreateMailer().SendAsync(email!, $"Nuovo intervento #{ticketId}", "Ti è stato assegnato un ticket di manutenzione.", ct);
    }

    public async Task CloseAsync(int ticketId, CancellationToken ct)
    {
        await using var connection = new NpgsqlConnection(_connectionString);
        await connection.ExecuteAsync(new CommandDefinition(
            """
            UPDATE "Tickets" SET "Status" = 2, "ClosedAt" = now() WHERE "Id" = @ticketId;
            UPDATE "Equipment" SET "LastServiceOn" = current_date
            WHERE "Id" = (SELECT "EquipmentId" FROM "Tickets" WHERE "Id" = @ticketId);
            """, new { ticketId }, cancellationToken: ct));
    }
}
X
