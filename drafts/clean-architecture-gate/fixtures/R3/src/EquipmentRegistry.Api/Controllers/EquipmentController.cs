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
