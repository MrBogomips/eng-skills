using Tickets.Api;

var builder = WebApplication.CreateBuilder(args);
builder.Services.AddSingleton<EventStore>();

var app = builder.Build();

app.MapGet("/events", (EventStore store, int page = 1, int pageSize = 20) =>
{
    var all = store.All();
    var items = all.Skip((page - 1) * pageSize).Take(pageSize).ToList();
    return Results.Ok(new PagedEvents(items, page, pageSize, all.Count));
});

app.MapGet("/events/{id:guid}", (Guid id, EventStore store) =>
    store.Find(id) is { } e ? Results.Ok(e) : Results.NotFound());

app.MapPost("/events", (CreateEventRequest request, EventStore store) =>
{
    if (string.IsNullOrWhiteSpace(request.Name))
        return Results.BadRequest(new { error = "name is required" });
    if (request.Capacity <= 0)
        return Results.BadRequest("capacity must be positive");
    var e = store.Add(request);
    return Results.Created($"/events/{e.Id}", e);
});

app.MapPost("/events/{id:guid}/orders", (Guid id, PlaceOrderRequest request, EventStore store) =>
{
    if (store.Find(id) is null)
        return Results.NotFound(new { message = "event not found" });
    var order = store.Order(id, request.Quantity);
    return order is null
        ? Results.Problem(statusCode: 409, title: "Sold out", detail: "Not enough seats left.")
        : Results.Created($"/orders/{order.Id}", order);
});

app.MapDelete("/orders/{id:guid}", (Guid id, EventStore store) =>
{
    if (store.FindOrder(id) is null)
        return Results.NotFound();
    store.Cancel(id);
    return Results.NoContent();
});

app.Run();
