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
