using Microsoft.EntityFrameworkCore;
using VetNet.BuildingBlocks;

namespace VetNet.Modules.Clinical;

public record CloseVisit(Guid VisitId, decimal MeasuredWeightKg);

public class CloseVisitHandler(ClinicalDbContext db, IEventBus bus)
{
    public async Task Handle(CloseVisit cmd, CancellationToken ct)
    {
        var visit = await db.Visits.Include(v => v.Patient).Include(v => v.Diagnoses)
            .SingleAsync(v => v.Id == cmd.VisitId, ct);

        visit.Close();
        visit.Patient.WeightKg = cmd.MeasuredWeightKg;

        await db.SaveChangesAsync(ct);
        await bus.Publish(new VisitClosed(visit.Id, visit.ClinicId, visit.Patient.Id, visit.ClosedAt!.Value), ct);
    }
}
