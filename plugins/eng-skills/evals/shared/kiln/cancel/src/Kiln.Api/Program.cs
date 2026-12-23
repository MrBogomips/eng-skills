using Kiln.Api;
using Kiln.Api.Data;
using Kiln.Api.Reservations;
using Kiln.Domain;
using Microsoft.EntityFrameworkCore;
using RabbitMQ.Client;

var builder = WebApplication.CreateBuilder(args);
builder.Services.AddDbContext<KilnDb>(o => o.UseNpgsql(builder.Configuration.GetConnectionString("Kiln")));
builder.Services.AddSingleton(TimeProvider.System);
builder.Services.AddSingleton<IConnection>(_ =>
    new ConnectionFactory { Uri = new Uri(builder.Configuration["Broker"]!) }.CreateConnectionAsync().GetAwaiter().GetResult());
builder.Services.AddSingleton<IEventBus, RabbitEventBus>();
builder.Services.AddScoped<ReserveHandler>();
builder.Services.AddScoped<CloseFiringHandler>();
builder.Services.AddScoped<CancelHandler>();
var app = builder.Build();

app.Use(async (context, next) =>
{
    try
    {
        await next(context);
    }
    catch (DomainException e)
    {
        context.Response.StatusCode = e.Code.EndsWith("not_found") ? 404 : 409;
        await context.Response.WriteAsJsonAsync(new { code = e.Code });
    }
});
app.MapPost("/firings/{id:guid}/reservations",
    async (Guid id, ReserveBody body, ReserveHandler handler, CancellationToken ct) =>
        Results.Created($"/firings/{id}", new { id = await handler.HandleAsync(new Reserve(id, body.MemberId, body.Litres), ct) }));
app.MapDelete("/firings/{id:guid}/reservations/{memberId:guid}",
    async (Guid id, Guid memberId, CancelHandler handler, CancellationToken ct) =>
        Results.Ok(new { refundPercent = await handler.HandleAsync(new Cancel(id, memberId), ct) }));
app.MapPost("/firings/{id:guid}/close",
    async (Guid id, CloseBody body, CloseFiringHandler handler, CancellationToken ct) =>
    {
        await handler.HandleAsync(new CloseFiring(id, body.CostCents), ct);
        return Results.NoContent();
    });
app.Run();

public sealed record ReserveBody(Guid MemberId, int Litres);
public sealed record CloseBody(long CostCents);
public partial class Program;
