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
