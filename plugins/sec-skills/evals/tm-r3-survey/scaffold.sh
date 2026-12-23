#!/usr/bin/env bash
set -euo pipefail
git init -q -b main
mkdir -p '.github/workflows'
cat > '.github/workflows/ci.yml' <<'X'
name: ci
on:
  pull_request:
  push:
    branches: [main]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - uses: actions/setup-dotnet@v5
        with:
          dotnet-version: 10.0.x
      - run: dotnet test tests/Repairs.Tests
X
mkdir -p '.'
cat > '.gitignore' <<'X'
bin/
obj/
X
mkdir -p '.'
cat > 'README.md' <<'X'
# Repairs

Repair requests of a housing association. A tenant writes an e-mail; the mail provider posts it to the service. The
triage agent, built on a language model, reads the request, picks a contractor, answers the tenant and approves small
costs. Staff see every request.

    dotnet test tests/Repairs.Tests
X
mkdir -p 'src/Repairs.Api/Agent'
cat > 'src/Repairs.Api/Agent/AgentTools.cs' <<'X'
using Repairs.Api.Domain;

namespace Repairs.Api.Agent;

public sealed class AgentTools(HttpClient http, RepairStore store)
{
    public static readonly string[] Names = ["assign_contractor", "approve_cost", "send_mail", "open_page"];

    public async Task<string> RunAsync(RepairRequest request, ToolCall call)
    {
        string Text(string name) => call.Arguments[name].GetString()!;
        switch (call.Name)
        {
            case "assign_contractor":
                store.Assign(request.Id, Text("contractor"));
                return "assigned";
            case "approve_cost":
                request.ApprovedCost = call.Arguments["amount"].GetDecimal();
                return "approved";
            case "send_mail":
                await http.PostAsJsonAsync("https://mail.example.com/v1/messages", new { to = Text("to"), text = Text("text") });
                return "sent";
            case "open_page":
                return await http.GetStringAsync(Text("url"));
            default:
                return "unknown tool";
        }
    }
}
X
mkdir -p 'src/Repairs.Api/Agent'
cat > 'src/Repairs.Api/Agent/ModelClient.cs' <<'X'
using System.Text.Json;

namespace Repairs.Api.Agent;

public sealed record Message(string Role, string Text);
public sealed record ToolCall(string Name, Dictionary<string, JsonElement> Arguments);
public sealed record ModelReply(string Text, ToolCall? Call);

public sealed class ModelClient(HttpClient http)
{
    public async Task<ModelReply> NextAsync(IReadOnlyList<Message> messages)
    {
        var response = await http.PostAsJsonAsync("/v1/next", new { messages, tools = AgentTools.Names });
        response.EnsureSuccessStatusCode();
        return (await response.Content.ReadFromJsonAsync<ModelReply>())!;
    }
}
X
mkdir -p 'src/Repairs.Api/Agent'
cat > 'src/Repairs.Api/Agent/TriageAgent.cs' <<'X'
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
X
mkdir -p 'src/Repairs.Api/Domain'
cat > 'src/Repairs.Api/Domain/RepairStore.cs' <<'X'
using System.Collections.Concurrent;

namespace Repairs.Api.Domain;

public sealed record Tenant(string Email, string Name, string Phone, string Address);
public sealed record Contractor(string Id, string Name, string Trade, string Email);

public sealed class RepairRequest
{
    public Guid Id { get; init; } = Guid.NewGuid();
    public required string From { get; init; }
    public required string Subject { get; init; }
    public required string Body { get; init; }
    public string? ContractorId { get; set; }
    public decimal ApprovedCost { get; set; }
}

public sealed class RepairStore
{
    public ConcurrentDictionary<Guid, RepairRequest> Requests { get; } = new();
    public ConcurrentDictionary<string, Tenant> Tenants { get; } = new();
    public ConcurrentDictionary<string, Contractor> Contractors { get; } = new();

    public void Assign(Guid requestId, string contractorId)
    {
        if (!Contractors.ContainsKey(contractorId))
            throw new InvalidOperationException("The contractor is not in the register.");
        Requests[requestId].ContractorId = contractorId;
    }
}
X
mkdir -p 'src/Repairs.Api/Endpoints'
cat > 'src/Repairs.Api/Endpoints/MailWebhook.cs' <<'X'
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
X
mkdir -p 'src/Repairs.Api/Endpoints'
cat > 'src/Repairs.Api/Endpoints/RequestEndpoints.cs' <<'X'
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
X
mkdir -p 'src/Repairs.Api'
cat > 'src/Repairs.Api/Program.cs' <<'X'
using Repairs.Api.Agent;
using Repairs.Api.Domain;
using Repairs.Api.Endpoints;
using Repairs.Api.Security;

var builder = WebApplication.CreateBuilder(args);
builder.Services.AddAuthentication("Bearer").AddJwtBearer(options =>
{
    options.Authority = builder.Configuration["Auth:Authority"];
    options.Audience = "repairs-api";
});
builder.Services.AddAuthorizationBuilder().AddPolicy("staff", policy => policy.RequireRole("staff"));
builder.Services.AddSingleton<RepairStore>();
builder.Services.AddSingleton(new MailSignature(builder.Configuration["Mail:WebhookKey"] ?? ""));
builder.Services.AddHttpClient<ModelClient>(client => client.BaseAddress = new Uri("https://models.example.com"));
builder.Services.AddHttpClient<AgentTools>();
builder.Services.AddScoped<TriageAgent>();

var app = builder.Build();
app.UseAuthentication();
app.UseAuthorization();
app.MapMailWebhook();
app.MapRequests();
app.Run();

public partial class Program;
X
mkdir -p 'src/Repairs.Api'
cat > 'src/Repairs.Api/Repairs.Api.csproj' <<'X'
<Project Sdk="Microsoft.NET.Sdk.Web">
  <PropertyGroup>
    <TargetFramework>net10.0</TargetFramework>
    <Nullable>enable</Nullable>
    <ImplicitUsings>enable</ImplicitUsings>
  </PropertyGroup>
  <ItemGroup>
    <PackageReference Include="Microsoft.AspNetCore.Authentication.JwtBearer" Version="10.0.0" />
  </ItemGroup>
</Project>
X
mkdir -p 'src/Repairs.Api/Security'
cat > 'src/Repairs.Api/Security/MailSignature.cs' <<'X'
using System.Security.Cryptography;
using System.Text;

namespace Repairs.Api.Security;

public sealed class MailSignature(string key)
{
    public bool IsValid(string body, string? signature)
    {
        if (key.Length == 0 || string.IsNullOrEmpty(signature)) return false;
        var expected = Convert.ToHexString(HMACSHA256.HashData(Encoding.UTF8.GetBytes(key), Encoding.UTF8.GetBytes(body)));
        return CryptographicOperations.FixedTimeEquals(
            Encoding.ASCII.GetBytes(expected), Encoding.ASCII.GetBytes(signature.ToUpperInvariant()));
    }
}
X
mkdir -p 'tests/Repairs.Tests'
cat > 'tests/Repairs.Tests/MailSignatureTests.cs' <<'X'
using Repairs.Api.Security;
using Xunit;

namespace Repairs.Tests;

public class MailSignatureTests
{
    [Theory]
    [InlineData(null)]
    [InlineData("")]
    [InlineData("00")]
    public void Refuses_a_mail_without_a_valid_signature(string? signature) =>
        Assert.False(new MailSignature("test-key").IsValid("{}", signature));

    [Fact]
    public void Refuses_everything_without_a_key() => Assert.False(new MailSignature("").IsValid("{}", "00"));
}
X
mkdir -p 'tests/Repairs.Tests'
cat > 'tests/Repairs.Tests/RepairStoreTests.cs' <<'X'
using Repairs.Api.Domain;
using Xunit;

namespace Repairs.Tests;

public class RepairStoreTests
{
    [Fact]
    public void Refuses_a_contractor_outside_the_register()
    {
        var store = new RepairStore();
        var request = new RepairRequest { From = "t@example.com", Subject = "Tap", Body = "It drips" };
        store.Requests[request.Id] = request;
        Assert.Throws<InvalidOperationException>(() => store.Assign(request.Id, "unknown"));
    }
}
X
mkdir -p 'tests/Repairs.Tests'
cat > 'tests/Repairs.Tests/Repairs.Tests.csproj' <<'X'
<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <TargetFramework>net10.0</TargetFramework>
    <Nullable>enable</Nullable>
    <ImplicitUsings>enable</ImplicitUsings>
  </PropertyGroup>
  <ItemGroup>
    <PackageReference Include="Microsoft.NET.Test.Sdk" Version="17.14.1" />
    <PackageReference Include="xunit" Version="2.9.3" />
    <PackageReference Include="xunit.runner.visualstudio" Version="3.1.4" />
  </ItemGroup>
  <ItemGroup>
    <ProjectReference Include="../../src/Repairs.Api/Repairs.Api.csproj" />
  </ItemGroup>
</Project>
X
git add -A && git -c user.name=dev -c user.email=dev@example.com commit -qm 'feat: first version'
