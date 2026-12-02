namespace VetNet.Modules.Clinical;

public class Visit
{
    private Visit() { }
    public Visit(Guid id, Guid clinicId, Patient patient, Guid vetId)
    { Id = id; ClinicId = clinicId; Patient = patient; VetId = vetId; OpenedAt = DateTime.UtcNow; }

    public Guid Id { get; private set; }
    public Guid ClinicId { get; private set; }
    public Patient Patient { get; private set; } = null!;
    public Guid VetId { get; private set; }
    public DateTime OpenedAt { get; private set; }
    public DateTime? ClosedAt { get; private set; }
    public List<Diagnosis> Diagnoses { get; set; } = new();
    public uint Version { get; private set; }

    public void Close()
    {
        if (ClosedAt is not null) throw new InvalidOperationException("Visita già chiusa");
        if (Diagnoses.Count == 0) throw new InvalidOperationException("Serve almeno una diagnosi");
        ClosedAt = DateTime.UtcNow;
    }
}

public class Diagnosis
{
    public int Id { get; set; }
    public string Code { get; set; } = "";
    public string Notes { get; set; } = "";
}

public record VisitClosed(Guid VisitId, Guid ClinicId, Guid PatientId, DateTime ClosedAt);
