using Bookings.Api;
using Npgsql;

var builder = WebApplication.CreateBuilder(args);

builder.Services.AddSingleton(NpgsqlDataSource.Create(builder.Configuration.GetConnectionString("Ferry")!));
builder.Services.AddSingleton<ManifestPublisher>();
builder.Services.AddScoped<BookingService>();
builder.Services.AddScoped<CrossingQuery>();
builder.Services.AddHttpClient<PaymentClient>(client =>
    client.BaseAddress = new Uri(builder.Configuration["Payments:BaseUrl"]!));
builder.Services.AddHttpClient<TideClient>(client =>
    client.BaseAddress = new Uri(builder.Configuration["Tides:BaseUrl"]!));

var app = builder.Build();

app.MapGet("/crossings/{day}", async (DateOnly day, CrossingQuery query, CancellationToken ct) =>
    await query.ForDayAsync(day, ct));

app.MapPost("/bookings", async (BookingRequest request, BookingService service, CancellationToken ct) =>
    await service.BookAsync(request, ct) is { } booking
        ? Results.Created($"/bookings/{booking.Id}", booking)
        : Results.UnprocessableEntity());

app.Run();
