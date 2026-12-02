namespace VetNet.Modules.Pharmacy;

/// A line of a Clinical prescription, stored by Pharmacy so dispensing can update it.
public class PrescriptionLine
{
    private PrescriptionLine() { }
    public PrescriptionLine(Guid prescriptionId, string drugCode, decimal dose, string unit, int days)
    { PrescriptionId = prescriptionId; DrugCode = drugCode; Dose = dose; Unit = unit; Days = days; }

    public int Id { get; private set; }
    public Guid PrescriptionId { get; private set; }
    public string DrugCode { get; private set; } = "";
    public decimal Dose { get; private set; }
    public string Unit { get; private set; } = "";
    public int Days { get; private set; }
    public bool Dispensed { get; private set; }

    public void MarkDispensed() => Dispensed = true;
}
