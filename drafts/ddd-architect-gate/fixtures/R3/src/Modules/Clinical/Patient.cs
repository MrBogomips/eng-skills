namespace VetNet.Modules.Clinical;

public class Patient
{
    private Patient() { }
    public Patient(Guid id, string name, string species, DateOnly birthDate)
    { Id = id; Name = name; Species = species; BirthDate = birthDate; }

    public Guid Id { get; private set; }
    public string Name { get; private set; } = "";
    public string Species { get; private set; } = "";
    public DateOnly BirthDate { get; private set; }
    public decimal WeightKg { get; set; }
    public uint Version { get; private set; }
}
