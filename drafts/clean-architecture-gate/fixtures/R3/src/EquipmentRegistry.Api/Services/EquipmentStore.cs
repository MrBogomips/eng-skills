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
