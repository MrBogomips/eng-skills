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
