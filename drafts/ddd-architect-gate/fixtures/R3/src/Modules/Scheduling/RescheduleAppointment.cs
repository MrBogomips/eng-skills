namespace VetNet.Modules.Scheduling;

public record RescheduleAppointment(Guid AppointmentId, DateTime NewSlot);

public class RescheduleAppointmentHandler(SchedulingDbContext db)
{
    public async Task Handle(RescheduleAppointment cmd, CancellationToken ct)
    {
        var a = await db.Appointments.FindAsync([cmd.AppointmentId], ct)
            ?? throw new KeyNotFoundException();
        switch (a.Status)
        {
            case AppointmentStatus.Requested:
            case AppointmentStatus.Confirmed:
            case AppointmentStatus.NoShow:
                a.MoveTo(cmd.NewSlot);
                a.Status = AppointmentStatus.Confirmed;
                break;
            default:
                throw new InvalidOperationException($"Impossibile spostare da {a.Status}");
        }
        await db.SaveChangesAsync(ct);
    }
}
