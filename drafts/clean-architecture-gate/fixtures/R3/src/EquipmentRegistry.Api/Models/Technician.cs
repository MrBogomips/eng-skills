namespace EquipmentRegistry.Api.Models;

public class Technician
{
    public int Id { get; set; }
    public string FullName { get; set; } = "";
    public string Email { get; set; } = "";
    public string Phone { get; set; } = "";
    public bool External { get; set; }
}
