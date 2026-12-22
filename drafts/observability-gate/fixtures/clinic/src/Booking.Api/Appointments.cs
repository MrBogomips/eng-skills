using System.Collections.Concurrent;

namespace Booking.Api;

public record BookingRequest(string PatientName, string Phone, string PolicyNumber, DateTimeOffset At);

public record Appointment(Guid Id, string PatientName, string Phone, DateTimeOffset At);

public class AppointmentStore
{
    private readonly ConcurrentDictionary<Guid, Appointment> _items = new();

    public void Add(Appointment appointment) => _items[appointment.Id] = appointment;

    public Appointment? Find(Guid id) => _items.GetValueOrDefault(id);
}

public class AppointmentService(
    AppointmentStore store,
    InsuranceClient insurance,
    BookingPublisher publisher,
    ILogger<AppointmentService> logger)
{
    public async Task<Appointment?> BookAsync(BookingRequest request, CancellationToken ct)
    {
        logger.LogInformation("Booking for {Patient} at {Phone}", request.PatientName, request.Phone);

        if (!await insurance.IsCoveredAsync(request.PolicyNumber, ct))
        {
            logger.LogWarning($"Policy not covered for appointment at {request.At}");
            return null;
        }

        var appointment = new Appointment(Guid.NewGuid(), request.PatientName, request.Phone, request.At);
        store.Add(appointment);
        await publisher.PublishBookedAsync(appointment, ct);

        logger.LogInformation("Appointment {AppointmentId} booked", appointment.Id);
        return appointment;
    }
}
