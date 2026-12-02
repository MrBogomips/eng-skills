namespace VetNet.Modules.Scheduling;

public enum AppointmentStatus { Requested, Confirmed, CheckedIn, Completed, Cancelled, NoShow }

public class Appointment
{
    private Appointment() { }
    public Appointment(Guid id, Guid clinicId, Guid patientId, DateTime slot)
    { Id = id; ClinicId = clinicId; PatientId = patientId; Slot = slot; Status = AppointmentStatus.Requested; }

    public Guid Id { get; private set; }
    public Guid ClinicId { get; private set; }
    public Guid PatientId { get; private set; }
    public DateTime Slot { get; private set; }
    public AppointmentStatus Status { get; internal set; }
    public uint Version { get; private set; }

    internal void MoveTo(DateTime slot) => Slot = slot;
}
