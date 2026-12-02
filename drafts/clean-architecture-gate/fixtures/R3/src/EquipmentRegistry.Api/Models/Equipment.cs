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
