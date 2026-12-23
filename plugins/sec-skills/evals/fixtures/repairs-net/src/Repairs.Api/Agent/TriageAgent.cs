using System.Text.Json;
using Repairs.Api.Domain;

namespace Repairs.Api.Agent;

public sealed class TriageAgent(ModelClient model, AgentTools tools, RepairStore store, ILogger<TriageAgent> log)
{
    private const string Instructions = """
        You triage repair requests of a housing association. Pick a contractor of the right trade, answer the tenant
        and approve the cost. Never approve more than 200 euros. Open the pages the tenant links to when they help.
        """;

    public async Task TriageAsync(RepairRequest request)
    {
        store.Tenants.TryGetValue(request.From, out var tenant);
        var messages = new List<Message>
        {
            new("system", Instructions),
            new("system", $"Tenant: {tenant}. Contractors: {string.Join("; ", store.Contractors.Values)}"),
            new("user", $"{request.Subject}\n{request.Body}"),
        };
        for (var step = 0; step < 12; step++)
        {
            var reply = await model.NextAsync(messages);
            if (reply.Call is null) return;
            log.LogInformation("Request {Id}: tool {Tool}", request.Id, reply.Call.Name);
            var result = await tools.RunAsync(request, reply.Call);
            messages.Add(new("assistant", JsonSerializer.Serialize(reply.Call)));
            messages.Add(new("tool", result));
        }
    }
}
