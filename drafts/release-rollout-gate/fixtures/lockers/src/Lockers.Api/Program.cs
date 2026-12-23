using Lockers.Api;
using Npgsql;
using Prometheus;

var builder = WebApplication.CreateBuilder(args);

builder.Services.AddSingleton(NpgsqlDataSource.Create(builder.Configuration.GetConnectionString("Lockers")!));
builder.Services.AddSingleton(new Flags(builder.Configuration["FlagsFile"]!));
builder.Services.AddScoped<DoorService>();

var app = builder.Build();

app.MapPost("/doors/{door:guid}/open", async (Guid door, OpenRequest request, DoorService service, CancellationToken ct) =>
    await service.OpenAsync(door, request.Pin, ct) ? Results.NoContent() : Results.Forbid());

app.MapMetrics();
app.Run();

public record OpenRequest(string Pin);
