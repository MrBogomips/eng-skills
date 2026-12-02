using Microsoft.EntityFrameworkCore;

namespace VetNet.Modules.Clinical;

public record VisitOfDayDto(Guid VisitId, string PatientName, DateTime OpenedAt, bool Closed);

public class GetVisitsOfDayQuery(ClinicalDbContext db)
{
    public Task<List<VisitOfDayDto>> Handle(Guid clinicId, DateOnly day, CancellationToken ct)
    {
        var from = day.ToDateTime(TimeOnly.MinValue);
        var to = from.AddDays(1);
        return db.Visits.AsNoTracking()
            .Where(v => v.ClinicId == clinicId && v.OpenedAt >= from && v.OpenedAt < to)
            .Select(v => new VisitOfDayDto(v.Id, v.Patient.Name, v.OpenedAt, v.ClosedAt != null))
            .ToListAsync(ct);
    }
}
