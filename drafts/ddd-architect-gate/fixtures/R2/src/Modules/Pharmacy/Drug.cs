namespace VetNet.Modules.Pharmacy;

public class Drug
{
    private Drug() { }
    public Drug(string code, string name, string[] activeSubstances, string[] interactsWith)
    { Code = code; Name = name; ActiveSubstances = activeSubstances; InteractsWith = interactsWith; }
    public string Code { get; private set; } = "";
    public string Name { get; private set; } = "";
    public string[] ActiveSubstances { get; private set; } = [];
    public string[] InteractsWith { get; private set; } = [];
}

public class ClinicStock
{
    private ClinicStock() { }
    public ClinicStock(Guid clinicId, string drugCode, int quantity) { ClinicId = clinicId; DrugCode = drugCode; Quantity = quantity; }
    public Guid ClinicId { get; private set; }
    public string DrugCode { get; private set; } = "";
    public int Quantity { get; private set; }
    public uint Version { get; private set; }

    public void Decrease(int amount)
    {
        if (amount > Quantity) throw new InvalidOperationException("Stock insufficiente");
        Quantity -= amount;
    }
}
