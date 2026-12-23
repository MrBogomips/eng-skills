using Repairs.Api.Domain;

namespace Repairs.Api.Endpoints;

public static class RequestEndpoints
{
    public static void MapRequests(this WebApplication app)
    {
        var requests = app.MapGroup("/requests").RequireAuthorization("staff");
        requests.MapGet("/", (RepairStore store) => store.Requests.Values);
        requests.MapGet("/{id:guid}", (Guid id, RepairStore store) =>
            store.Requests.TryGetValue(id, out var request) ? Results.Ok(request) : Results.NotFound());
    }
}
