namespace VetNet.Modules.Scheduling;

public record CancelAppointment(Guid AppointmentId);

public class CancelAppointmentHandler(SchedulingDbContext db)
{
    public async Task Handle(CancelAppointment cmd, CancellationToken ct)
    {
        var a = await db.Appointments.FindAsync([cmd.AppointmentId], ct)
            ?? throw new KeyNotFoundException();
        switch (a.Status)
        {
            case AppointmentStatus.Requested:
            case AppointmentStatus.Confirmed:
                a.Status = AppointmentStatus.Cancelled;
                break;
            case AppointmentStatus.CheckedIn:
            case AppointmentStatus.Completed:
            case AppointmentStatus.Cancelled:
            case AppointmentStatus.NoShow:
                throw new InvalidOperationException($"Impossibile annullare da {a.Status}");
        }
        await db.SaveChangesAsync(ct);
    }
}
