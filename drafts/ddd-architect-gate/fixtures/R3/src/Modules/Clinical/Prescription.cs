namespace VetNet.Modules.Clinical;

public class Prescription
{
    private Prescription() { }
    public Prescription(Guid id, Guid patientId, Guid vetId)
    { Id = id; PatientId = patientId; VetId = vetId; IssuedAt = DateTime.UtcNow; }

    public Guid Id { get; private set; }
    public Guid PatientId { get; private set; }
    public Guid VetId { get; private set; }
    public DateTime IssuedAt { get; private set; }
    public bool Revoked { get; private set; }
    public uint Version { get; private set; }

    public void Revoke() => Revoked = true;
}
