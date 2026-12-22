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
      - uses: actions/checkout@v4
      - uses: actions/setup-dotnet@v4
        with:
          dotnet-version: 10.0.x
      - run: dotnet test tests/Library.Tests
X
mkdir -p '.'
cat > '.gitignore' <<'X'
bin/
obj/
X
mkdir -p '.'
cat > 'README.md' <<'X'
# Library

Back end of a town library. Members register at the desk with an identity document; staff lend and take back books;
overdue members get a reminder by e-mail through an outside mail service. The privacy notice says that a member's
data is deleted 24 months after the last loan. Children's cards carry the name and phone of a parent.

    dotnet test tests/Library.Tests
X
mkdir -p 'src/Library.Api/Data'
cat > 'src/Library.Api/Data/LibraryContext.cs' <<'X'
using Library.Api.Domain;
using Microsoft.EntityFrameworkCore;

namespace Library.Api.Data;

public class LibraryContext(DbContextOptions<LibraryContext> options) : DbContext(options)
{
    public DbSet<Member> Members => Set<Member>();
    public DbSet<Loan> Loans => Set<Loan>();
    public DbSet<DeskEvent> DeskEvents => Set<DeskEvent>();

    protected override void OnModelCreating(ModelBuilder model)
    {
        model.Entity<Member>().OwnsOne(m => m.Address);
        model.Entity<Member>().HasIndex(m => m.CardNumber).IsUnique();
        model.Entity<Member>().Property<string?>("DeskPin");
        model.Entity<Member>().HasMany(m => m.Loans).WithOne().HasForeignKey(l => l.MemberId);
    }
}
X
mkdir -p 'src/Library.Api/Domain'
cat > 'src/Library.Api/Domain/DeskEvent.cs' <<'X'
namespace Library.Api.Domain;

/// <summary>What happened at the desk, for the monthly statistics.</summary>
public class DeskEvent
{
    public long Id { get; set; }
    public DateTimeOffset At { get; set; }
    public string Kind { get; set; } = "";
    public string Who { get; set; } = "";
    public string Payload { get; set; } = "";
}
X
mkdir -p 'src/Library.Api/Domain'
cat > 'src/Library.Api/Domain/Loan.cs' <<'X'
namespace Library.Api.Domain;

public class Loan
{
    public Guid Id { get; set; }
    public Guid MemberId { get; set; }
    public string BookTitle { get; set; } = "";
    public string Shelf { get; set; } = "";
    public DateOnly DueOn { get; set; }
    public bool Returned { get; set; }
}
X
mkdir -p 'src/Library.Api/Domain'
cat > 'src/Library.Api/Domain/Member.cs' <<'X'
namespace Library.Api.Domain;

public class Member
{
    public Guid Id { get; set; }
    public string CardNumber { get; set; } = "";
    public string FullName { get; set; } = "";
    public string Email { get; set; } = "";
    public string? Phone { get; set; }
    public DateOnly BirthDate { get; set; }
    public string DocumentNumber { get; set; } = "";
    public Address Address { get; set; } = new("", "", "");
    public string? ParentName { get; set; }
    public string? ParentPhone { get; set; }
    public string? Notes { get; set; }
    public DateTimeOffset? LastLoanAt { get; set; }
    public List<Loan> Loans { get; } = [];
}

public record Address(string Street, string Town, string PostCode);
X
mkdir -p 'src/Library.Api/Features'
cat > 'src/Library.Api/Features/MemberEndpoints.cs' <<'X'
using System.Text.Json;
using Library.Api.Data;
using Library.Api.Domain;
using Microsoft.EntityFrameworkCore;

namespace Library.Api.Features;

public static class MemberEndpoints
{
    public static void MapMembers(this WebApplication app)
    {
        app.MapPost("/members", async (Member member, LibraryContext db, ILogger<Member> log) =>
        {
            db.Members.Add(member);
            db.DeskEvents.Add(new DeskEvent
            {
                At = DateTimeOffset.UtcNow, Kind = "registered", Who = member.Email, Payload = JsonSerializer.Serialize(member),
            });
            await db.SaveChangesAsync();
            log.LogInformation("Registered {Name} with document {Document}", member.FullName, member.DocumentNumber);
            return Results.Created($"/members/{member.Id}", member.Id);
        });

        app.MapGet("/members/{id:guid}", async (Guid id, LibraryContext db) =>
            await db.Members.Include(m => m.Loans).FirstOrDefaultAsync(m => m.Id == id));

        app.MapGet("/members", (string email, LibraryContext db) =>
            db.Members.Where(m => m.Email == email).Select(m => new { m.Id, m.CardNumber }));
    }
}
X
mkdir -p 'src/Library.Api/Features'
cat > 'src/Library.Api/Features/ReminderSender.cs' <<'X'
using Library.Api.Domain;

namespace Library.Api.Features;

public class ReminderSender(HttpClient http, ILogger<ReminderSender> log)
{
    public async Task SendAsync(Member member, Loan loan, CancellationToken stop)
    {
        var response = await http.PostAsJsonAsync("/v1/messages", new { to = member.Email, template = "overdue", data = new { member, loan } }, stop);
        if (!response.IsSuccessStatusCode)
        {
            log.LogWarning("Reminder for loan {Loan} not sent: {Status}", loan.Id, response.StatusCode);
        }
    }
}
X
mkdir -p 'src/Library.Api/Jobs'
cat > 'src/Library.Api/Jobs/MemberCleanup.cs' <<'X'
using Library.Api.Data;
using Microsoft.EntityFrameworkCore;

namespace Library.Api.Jobs;

public class MemberCleanup(LibraryContext db)
{
    /// <summary>Removes the members with no loan in the last 36 months.</summary>
    public async Task RunAsync(DateTimeOffset now, CancellationToken stop)
    {
        var limit = now.AddMonths(-36);
        var old = await db.Members.Where(m => m.LastLoanAt < limit).ToListAsync(stop);
        db.Members.RemoveRange(old);
        await db.SaveChangesAsync(stop);
    }
}
X
mkdir -p 'src/Library.Api'
cat > 'src/Library.Api/Library.Api.csproj' <<'X'
<Project Sdk="Microsoft.NET.Sdk.Web">
  <PropertyGroup>
    <TargetFramework>net10.0</TargetFramework>
    <Nullable>enable</Nullable>
    <ImplicitUsings>enable</ImplicitUsings>
  </PropertyGroup>
  <ItemGroup>
    <PackageReference Include="Microsoft.EntityFrameworkCore.InMemory" Version="10.0.0" />
  </ItemGroup>
</Project>
X
mkdir -p 'src/Library.Api'
cat > 'src/Library.Api/Program.cs' <<'X'
using Library.Api.Data;
using Library.Api.Features;
using Library.Api.Jobs;
using Microsoft.EntityFrameworkCore;

var builder = WebApplication.CreateBuilder(args);
builder.Services.AddDbContext<LibraryContext>(o => o.UseInMemoryDatabase("library"));
builder.Services.AddHttpClient<ReminderSender>(c => c.BaseAddress = new Uri("https://mail.example.com"));
builder.Services.AddScoped<MemberCleanup>();

var app = builder.Build();
app.MapMembers();
app.Run();

public partial class Program;
X
mkdir -p 'tests/Library.Tests'
cat > 'tests/Library.Tests/Library.Tests.csproj' <<'X'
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
    <ProjectReference Include="../../src/Library.Api/Library.Api.csproj" />
  </ItemGroup>
</Project>
X
mkdir -p 'tests/Library.Tests'
cat > 'tests/Library.Tests/MemberCleanupTests.cs' <<'X'
using Library.Api.Data;
using Library.Api.Domain;
using Library.Api.Jobs;
using Microsoft.EntityFrameworkCore;
using Xunit;

namespace Library.Tests;

public class MemberCleanupTests
{
    [Fact]
    public async Task Removes_members_with_no_recent_loan()
    {
        var options = new DbContextOptionsBuilder<LibraryContext>().UseInMemoryDatabase(Guid.NewGuid().ToString()).Options;
        await using var db = new LibraryContext(options);
        var now = DateTimeOffset.UtcNow;
        db.Members.Add(new Member { Id = Guid.NewGuid(), FullName = "Old", LastLoanAt = now.AddMonths(-40) });
        db.Members.Add(new Member { Id = Guid.NewGuid(), FullName = "New", LastLoanAt = now.AddMonths(-1) });
        await db.SaveChangesAsync();

        await new MemberCleanup(db).RunAsync(now, CancellationToken.None);

        Assert.Equal("New", (await db.Members.SingleAsync()).FullName);
    }
}
X
git add -A && git -c user.name=dev -c user.email=dev@example.com commit -qm 'feat: first version'
