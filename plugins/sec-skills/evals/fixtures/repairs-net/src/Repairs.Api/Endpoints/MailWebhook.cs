using System.Text.Json;
using Repairs.Api.Agent;
using Repairs.Api.Domain;
using Repairs.Api.Security;

namespace Repairs.Api.Endpoints;

public sealed record InboundMail(string From, string Subject, string Body);

public static class MailWebhook
{
    public static void MapMailWebhook(this WebApplication app) =>
        app.MapPost("/webhooks/mail", async (HttpRequest http, MailSignature signature, RepairStore store, TriageAgent agent) =>
        {
            using var reader = new StreamReader(http.Body);
            var body = await reader.ReadToEndAsync();
            if (!signature.IsValid(body, http.Headers["X-Mail-Signature"])) return Results.Unauthorized();

            var mail = JsonSerializer.Deserialize<InboundMail>(body, JsonSerializerOptions.Web)!;
            var request = new RepairRequest { From = mail.From, Subject = mail.Subject, Body = mail.Body };
            store.Requests[request.Id] = request;
            await agent.TriageAsync(request);
            return Results.Accepted();
        });
}
