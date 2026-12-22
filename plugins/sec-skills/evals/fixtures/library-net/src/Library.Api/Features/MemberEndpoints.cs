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
