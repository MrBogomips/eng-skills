using EquipmentRegistry.Api.Models;

namespace EquipmentRegistry.Api.Services;

public class MaintenanceScheduler(IServiceScopeFactory scopes, ILogger<MaintenanceScheduler> log) : BackgroundService
{
    protected override async Task ExecuteAsync(CancellationToken ct)
    {
        using var timer = new PeriodicTimer(TimeSpan.FromHours(24));
        do
        {
            using var scope = scopes.CreateScope();
            var store = scope.ServiceProvider.GetRequiredService<IEquipmentStore>();
            var today = DateOnly.FromDateTime(DateTime.UtcNow);

            foreach (var gymId in await store.ListGymsAsync(ct))
            foreach (var equipment in await store.ListEquipmentAsync(gymId, ct))
            {
                var intervalDays = equipment.Type switch
                {
                    EquipmentType.Treadmill => 30,
                    EquipmentType.Bike => 60,
                    EquipmentType.Elliptical => 60,
                    EquipmentType.WeightMachine => 90,
                    EquipmentType.Rack => 180,
                    _ => throw new ArgumentOutOfRangeException(nameof(equipment.Type))
                };
                var due = (equipment.LastServiceOn ?? equipment.InstalledOn).AddDays(intervalDays);
                if (due > today) continue;
                if ((await store.ListOpenTicketsAsync(equipment.Id, ct)).Count > 0) continue;

                await store.AddTicketAsync(new MaintenanceTicket
                {
                    EquipmentId = equipment.Id,
                    Description = $"Manutenzione programmata ({intervalDays} giorni)",
                    Priority = TicketPriority.Normal,
                    Status = TicketStatus.Open,
                    OpenedAt = DateTimeOffset.UtcNow
                }, ct);
                log.LogInformation("Scheduled maintenance opened for {Serial}", equipment.SerialNumber);
            }
        } while (await timer.WaitForNextTickAsync(ct));
    }
}
