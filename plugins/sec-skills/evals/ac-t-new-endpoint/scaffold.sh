#!/usr/bin/env bash
set -euo pipefail
git init -q -b main
mkdir -p '.github/workflows'
cat > '.github/workflows/ci.yml' <<'X'
name: CI
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-dotnet@v4
        with:
          dotnet-version: 10.0.x
      - run: dotnet test tests/Docks.Tests
X
mkdir -p '.'
cat > '.gitignore' <<'X'
bin/
obj/
X
mkdir -p '.'
cat > 'README.md' <<'X'
# Docks

Booking service for the unloading docks of a warehouse. Carriers book, move and cancel their own appointments;
dock clerks see and manage every appointment; the yard manager opens and closes gates.

    dotnet test tests/Docks.Tests
X
mkdir -p 'src/Docks.Api/Application'
cat > 'src/Docks.Api/Application/AppointmentService.cs' <<'X'
using System.Security.Claims;
using Docks.Api.Data;

namespace Docks.Api.Application;

public class AppointmentService(AppointmentStore store)
{
    public Appointment Book(string carrierId, int dock, DateTimeOffset slot)
    {
        var appointment = new Appointment(Guid.NewGuid(), carrierId, dock, slot);
        store.Save(appointment);
        return appointment;
    }

    public bool Cancel(Guid id, ClaimsPrincipal user)
    {
        var appointment = store.Find(id);
        if (appointment is null) return false;
        if (user.IsInRole("carrier") && appointment.CarrierId != user.FindFirstValue("carrier_id")) return false;
        store.Save(appointment with { Cancelled = true });
        return true;
    }

    public Appointment? Reschedule(Guid id, DateTimeOffset slot)
    {
        var appointment = store.Find(id);
        if (appointment is null) return null;
        var moved = appointment with { Slot = slot };
        store.Save(moved);
        return moved;
    }
}
X
mkdir -p 'src/Docks.Api/Controllers'
cat > 'src/Docks.Api/Controllers/GatesController.cs' <<'X'
using Docks.Api.Security;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;

namespace Docks.Api.Controllers;

[ApiController]
[Route("gates")]
[Authorize(Policy = Policies.GatesManage)]
public class GatesController : ControllerBase
{
    private static readonly HashSet<int> Open = [];

    [HttpPost("{number:int}/open")]
    public IActionResult OpenGate(int number)
    {
        Open.Add(number);
        return NoContent();
    }

    [HttpPost("{number:int}/close")]
    public IActionResult CloseGate(int number)
    {
        Open.Remove(number);
        return NoContent();
    }

    [HttpGet("{number:int}")]
    [AllowAnonymous]
    public IActionResult Status(int number) => Ok(new { number, open = Open.Contains(number) });
}
X
mkdir -p 'src/Docks.Api/Data'
cat > 'src/Docks.Api/Data/AppointmentStore.cs' <<'X'
using System.Security.Claims;

namespace Docks.Api.Data;

public record Appointment(Guid Id, string CarrierId, int Dock, DateTimeOffset Slot, bool Cancelled = false);

public class AppointmentStore
{
    private readonly Dictionary<Guid, Appointment> _items = [];

    public Appointment? Find(Guid id) => _items.GetValueOrDefault(id);

    public IReadOnlyList<Appointment> List(ClaimsPrincipal user) =>
        [.. _items.Values.Where(a => !user.IsInRole("carrier") || a.CarrierId == user.FindFirstValue("carrier_id"))];

    public IReadOnlyList<Appointment> All() => [.. _items.Values];

    public void Save(Appointment appointment) => _items[appointment.Id] = appointment;
}
X
mkdir -p 'src/Docks.Api'
cat > 'src/Docks.Api/Docks.Api.csproj' <<'X'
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
mkdir -p 'src/Docks.Api/Endpoints'
cat > 'src/Docks.Api/Endpoints/AppointmentEndpoints.cs' <<'X'
using System.Security.Claims;
using Docks.Api.Application;
using Docks.Api.Data;
using Docks.Api.Security;

namespace Docks.Api.Endpoints;

public record BookRequest(string CarrierId, int Dock, DateTimeOffset Slot);
public record RescheduleRequest(DateTimeOffset Slot);

public static class AppointmentEndpoints
{
    public static void MapAppointments(this WebApplication app)
    {
        var group = app.MapGroup("/appointments");

        group.MapGet("/", (AppointmentStore store, ClaimsPrincipal user) => store.List(user))
            .RequireAuthorization(Policies.AppointmentsRead);

        group.MapGet("/{id:guid}", (Guid id, AppointmentStore store, ClaimsPrincipal user) =>
        {
            var appointment = store.Find(id);
            if (appointment is null) return Results.NotFound();
            if (user.IsInRole("carrier") && appointment.CarrierId != user.FindFirstValue("carrier_id"))
                return Results.Forbid();
            return Results.Ok(appointment);
        }).RequireAuthorization(Policies.AppointmentsRead);

        group.MapPost("/", (BookRequest body, AppointmentService service) =>
                Results.Ok(service.Book(body.CarrierId, body.Dock, body.Slot)))
            .RequireAuthorization(Policies.AppointmentsBook);

        group.MapPost("/{id:guid}/reschedule", (Guid id, RescheduleRequest body, AppointmentService service) =>
            service.Reschedule(id, body.Slot) is { } moved ? Results.Ok(moved) : Results.NotFound());

        group.MapDelete("/{id:guid}", (Guid id, AppointmentService service, ClaimsPrincipal user) =>
                service.Cancel(id, user) ? Results.NoContent() : Results.NotFound())
            .RequireAuthorization(Policies.AppointmentsCancel);

        group.MapGet("/export", (AppointmentStore store) => store.All()).RequireAuthorization();
    }
}
X
mkdir -p 'src/Docks.Api'
cat > 'src/Docks.Api/Program.cs' <<'X'
using Docks.Api.Application;
using Docks.Api.Data;
using Docks.Api.Endpoints;
using Docks.Api.Security;
using Microsoft.AspNetCore.Authentication.JwtBearer;

var builder = WebApplication.CreateBuilder(args);

builder.Services.AddAuthentication(JwtBearerDefaults.AuthenticationScheme)
    .AddJwtBearer(options =>
    {
        options.Authority = builder.Configuration["Auth:Authority"];
        options.TokenValidationParameters.ValidateAudience = false;
        options.TokenValidationParameters.RoleClaimType = "roles";
    });
builder.Services.AddAuthorization(Policies.Register);
builder.Services.AddControllers();
builder.Services.AddSingleton<AppointmentStore>();
builder.Services.AddScoped<AppointmentService>();

var app = builder.Build();

app.UseAuthentication();
app.UseAuthorization();

app.MapGet("/health", () => Results.Ok("up"));
app.MapAppointments();
app.MapControllers();

app.Run();

public partial class Program;
X
mkdir -p 'src/Docks.Api/Security'
cat > 'src/Docks.Api/Security/Policies.cs' <<'X'
using Microsoft.AspNetCore.Authorization;

namespace Docks.Api.Security;

public static class Policies
{
    public const string AppointmentsRead = "appointments.read";
    public const string AppointmentsBook = "appointments.book";
    public const string AppointmentsCancel = "appointments.cancel";
    public const string GatesManage = "gates.manage";

    public static void Register(AuthorizationOptions options)
    {
        options.AddPolicy(AppointmentsRead, p => p.RequireRole("carrier", "clerk", "yard-manager"));
        options.AddPolicy(AppointmentsBook, p => p.RequireRole("carrier", "clerk"));
        options.AddPolicy(AppointmentsCancel, p => p.RequireRole("carrier", "clerk"));
        options.AddPolicy(GatesManage, p => p.RequireRole("yard-manager"));
    }
}
X
mkdir -p 'tests/Docks.Tests'
cat > 'tests/Docks.Tests/AppointmentTests.cs' <<'X'
using System.Net;
using System.Net.Http.Json;

namespace Docks.Tests;

public class AppointmentTests(DocksApp app) : IClassFixture<DocksApp>
{
    private static readonly object Booking = new { CarrierId = "c1", Dock = 4, Slot = DateTimeOffset.UtcNow };

    [Fact]
    public async Task Listing_appointments_without_a_user_is_refused()
    {
        var response = await app.As(null).GetAsync("/appointments/");
        Assert.Equal(HttpStatusCode.Unauthorized, response.StatusCode);
    }

    [Fact]
    public async Task A_carrier_books_an_appointment()
    {
        var response = await app.As("carrier", "c1").PostAsJsonAsync("/appointments/", Booking);
        Assert.Equal(HttpStatusCode.OK, response.StatusCode);
    }

    [Fact]
    public async Task A_carrier_cannot_open_a_gate()
    {
        var response = await app.As("carrier", "c1").PostAsync("/gates/2/open", null);
        Assert.Equal(HttpStatusCode.Forbidden, response.StatusCode);
    }
}
X
mkdir -p 'tests/Docks.Tests'
cat > 'tests/Docks.Tests/Docks.Tests.csproj' <<'X'
<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <TargetFramework>net10.0</TargetFramework>
    <Nullable>enable</Nullable>
    <ImplicitUsings>enable</ImplicitUsings>
  </PropertyGroup>
  <ItemGroup>
    <PackageReference Include="Microsoft.AspNetCore.Mvc.Testing" Version="10.0.0" />
    <PackageReference Include="Microsoft.NET.Test.Sdk" Version="17.14.1" />
    <PackageReference Include="xunit" Version="2.9.3" />
    <PackageReference Include="xunit.runner.visualstudio" Version="3.1.5" />
  </ItemGroup>
  <ItemGroup>
    <Using Include="Xunit" />
  </ItemGroup>
  <ItemGroup>
    <ProjectReference Include="../../src/Docks.Api/Docks.Api.csproj" />
  </ItemGroup>
</Project>
X
mkdir -p 'tests/Docks.Tests'
cat > 'tests/Docks.Tests/TestAuth.cs' <<'X'
using System.Security.Claims;
using System.Text.Encodings.Web;
using Microsoft.AspNetCore.Authentication;
using Microsoft.AspNetCore.Hosting;
using Microsoft.AspNetCore.Mvc.Testing;
using Microsoft.AspNetCore.TestHost;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Logging;
using Microsoft.Extensions.Options;

namespace Docks.Tests;

/// <summary>Signs a request in from the headers X-Role and X-Carrier; no header, no user.</summary>
public class TestAuthHandler(IOptionsMonitor<AuthenticationSchemeOptions> options, ILoggerFactory logger, UrlEncoder encoder)
    : AuthenticationHandler<AuthenticationSchemeOptions>(options, logger, encoder)
{
    protected override Task<AuthenticateResult> HandleAuthenticateAsync()
    {
        if (!Request.Headers.TryGetValue("X-Role", out var role)) return Task.FromResult(AuthenticateResult.NoResult());
        var claims = new List<Claim> { new(ClaimTypes.Role, role.ToString()) };
        if (Request.Headers.TryGetValue("X-Carrier", out var carrier)) claims.Add(new("carrier_id", carrier.ToString()));
        var principal = new ClaimsPrincipal(new ClaimsIdentity(claims, "Test"));
        return Task.FromResult(AuthenticateResult.Success(new AuthenticationTicket(principal, "Test")));
    }
}

public class DocksApp : WebApplicationFactory<Program>
{
    protected override void ConfigureWebHost(IWebHostBuilder builder) =>
        builder.ConfigureTestServices(services => services.AddAuthentication("Test")
            .AddScheme<AuthenticationSchemeOptions, TestAuthHandler>("Test", _ => { }));

    public HttpClient As(string? role, string? carrier = null)
    {
        var client = CreateClient();
        if (role is not null) client.DefaultRequestHeaders.Add("X-Role", role);
        if (carrier is not null) client.DefaultRequestHeaders.Add("X-Carrier", carrier);
        return client;
    }
}
X
git add -A && git -c user.name=dev -c user.email=dev@example.com commit -qm 'feat: first version'
