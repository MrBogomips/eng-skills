namespace VetNet.Modules.Clinical;

public class VaccinationRecord
{
    private readonly List<VaccineDose> _doses = new();
    private VaccinationRecord() { }
    public VaccinationRecord(Guid id, Guid patientId) { Id = id; PatientId = patientId; }

    public Guid Id { get; private set; }
    public Guid PatientId { get; private set; }
    public IReadOnlyCollection<VaccineDose> Doses => _doses;
    public uint Version { get; private set; }

    public void RecordDose(string vaccineCode, DateOnly givenOn) => _doses.Add(new VaccineDose(vaccineCode, givenOn));
    public DateOnly? LastDoseOf(string vaccineCode) =>
        _doses.Where(d => d.VaccineCode == vaccineCode).Select(d => (DateOnly?)d.GivenOn).Max();
}

public record VaccineDose(string VaccineCode, DateOnly GivenOn);
