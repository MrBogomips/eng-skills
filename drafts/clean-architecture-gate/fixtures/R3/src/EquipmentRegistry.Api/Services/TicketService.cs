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
