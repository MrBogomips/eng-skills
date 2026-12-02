namespace VetNet.Modules.Scheduling;

public record BookAppointment(Guid ClinicId, Guid PatientId, DateTime Slot);

public class BookAppointmentHandler(SchedulingDbContext db)
{
    public async Task<Guid> Handle(BookAppointment cmd, CancellationToken ct)
    {
        var appointment = new Appointment(Guid.NewGuid(), cmd.PatientId, cmd.ClinicId, cmd.Slot);
        db.Appointments.Add(appointment);
        await db.SaveChangesAsync(ct);
        return appointment.Id;
    }
}
