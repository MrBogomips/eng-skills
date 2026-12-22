using Booking.Api;

var builder = WebApplication.CreateBuilder(args);

builder.Services.AddSingleton<AppointmentStore>();
builder.Services.AddSingleton<BookingPublisher>();
builder.Services.AddScoped<AppointmentService>();
builder.Services.AddHttpClient<InsuranceClient>(client =>
    client.BaseAddress = new Uri(builder.Configuration["Insurance:BaseUrl"]!));

var app = builder.Build();

app.MapPost("/appointments", async (BookingRequest request, AppointmentService service, CancellationToken ct) =>
{
    var appointment = await service.BookAsync(request, ct);
    return appointment is null
        ? Results.UnprocessableEntity()
        : Results.Created($"/appointments/{appointment.Id}", appointment);
});

app.MapGet("/appointments/{id:guid}", (Guid id, AppointmentStore store) =>
    store.Find(id) is { } appointment ? Results.Ok(appointment) : Results.NotFound());

app.Run();
