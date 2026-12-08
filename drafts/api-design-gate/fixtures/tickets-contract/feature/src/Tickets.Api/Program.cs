using Tickets.Api;

var builder = WebApplication.CreateBuilder(args);
builder.Services.AddSingleton<EventStore>();
builder.Services.AddOpenApi();
builder.Services.AddProblemDetails();

var app = builder.Build();
app.MapOpenApi();

app.MapGet("/events", (EventStore store, int page = 1, int pageSize = 20) =>
{
    var all = store.All();
    var items = all.Skip((page - 1) * pageSize).Take(pageSize).ToList();
    return Results.Ok(new PagedEvents(items, page, pageSize, all.Count));
})
    .Produces<PagedEvents>();

app.MapGet("/events/{id:guid}", (Guid id, EventStore store) =>
    store.Find(id) is { } e ? Results.Ok(e) : Results.Problem(statusCode: 404, title: "Event not found"))
    .Produces<EventDto>()
    .ProducesProblem(404);

app.MapPost("/events", (CreateEventRequest request, EventStore store) =>
{
    if (string.IsNullOrWhiteSpace(request.Name))
        return Results.BadRequest(new { error = "name is required" });
    if (request.Capacity <= 0)
        return Results.BadRequest("capacity must be positive");
    var e = store.Add(request);
    return Results.Created($"/events/{e.Id}", e);
})
    .Produces<EventDto>(201)
    .Produces(400);

app.MapPost("/events/{id:guid}/orders", (Guid id, PlaceOrderRequest request, EventStore store) =>
{
    if (store.Find(id) is null)
        return Results.NotFound(new { message = "event not found" });
    var order = store.Order(id, request.Quantity);
    return order is null
        ? Results.Problem(statusCode: 409, title: "Sold out", detail: "Not enough seats left.")
        : Results.Created($"/orders/{order.Id}", order);
})
    .Produces<OrderDto>(201)
    .ProducesProblem(404)
    .ProducesProblem(409);

app.MapDelete("/orders/{id:guid}", (Guid id, EventStore store) =>
{
    if (store.FindOrder(id) is null)
        return Results.NotFound();
    store.Cancel(id);
    return Results.NoContent();
})
    .Produces(204)
    .ProducesProblem(404);

app.MapPatch("/events/{id:guid}", (Guid id, RescheduleRequest request, EventStore store) =>
{
    if (store.Find(id) is null)
        return Results.NotFound(new { error = "unknown event" });
    if (request.StartsAt < DateTimeOffset.UtcNow)
        return Results.BadRequest("startsAt must be in the future");
    return Results.NoContent();
});

app.MapGet("/events/{id:guid}/attendees", (Guid id, EventStore store) =>
    Results.Ok(Array.Empty<string>()))
    .ExcludeFromDescription();

app.Run();
