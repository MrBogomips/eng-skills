using Npgsql;
using Tickets.Api;

var builder = WebApplication.CreateBuilder(args);

builder.Services.AddSingleton(NpgsqlDataSource.Create(builder.Configuration.GetConnectionString("Tickets")!));
builder.Services.AddSingleton<SalePublisher>();
builder.Services.AddScoped<TicketService>();
builder.Services.AddHttpClient<PaymentClient>(client =>
    client.BaseAddress = new Uri(builder.Configuration["Payments:BaseUrl"]!));

var app = builder.Build();

app.MapPost("/tickets", async (SaleRequest request, TicketService service, CancellationToken ct) =>
    await service.SellAsync(request, ct) is { } ticket
        ? Results.Created($"/tickets/{ticket.Id}", ticket)
        : Results.UnprocessableEntity());

app.Run();
