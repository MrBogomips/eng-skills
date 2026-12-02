using EquipmentRegistry.Api.Services;

namespace EquipmentRegistry.Api.Reports;

public class MonthlyReportJob(
    IEquipmentStore store,
    [FromKeyedServices("archive")] IEquipmentStore archive,
    ReportExporter exporter,
    IConfiguration config)
{
    public async Task<string> RunAsync(DateOnly month, CancellationToken ct)
    {
        var path = Path.Combine(config["Reports:Folder"]!, $"manutenzioni-{month:yyyy-MM}.{exporter.FileExtension}");
        await using var file = File.Create(path);
        exporter.Begin(file, $"Manutenzioni {month:MM/yyyy}");

        foreach (var gymId in await store.ListGymsAsync(ct))
        {
            var stats = await store.GetMonthlyStatsAsync(gymId, month, ct);
            exporter.AppendSection($"Sede {gymId}", stats
                .Select(s => new[] { s.Model, s.Tickets.ToString(), s.AvgHoursToClose.ToString("F1") }).ToList());

            var retired = await archive.ListDecommissionedAsync(gymId, ct);
            if (retired.Count > 0)
                exporter.AppendSection($"Sede {gymId} - dismesse", retired
                    .Select(e => new[] { e.SerialNumber, e.Model, e.Type.ToString() }).ToList());
        }

        exporter.End();
        return path;
    }
}
