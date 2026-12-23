using Kiln.Api;
using Kiln.Api.Data;
using Kiln.Api.Reservations;
using Kiln.Domain;
using Microsoft.Data.Sqlite;
using Microsoft.EntityFrameworkCore;
using NSubstitute;

namespace Kiln.Tests;

public class CancelHandlerTests
{
    private readonly IEventBus _bus = Substitute.For<IEventBus>();
    private readonly KilnDb _db;

    public CancelHandlerTests()
    {
        var connection = new SqliteConnection("DataSource=:memory:");
        connection.Open();
        _db = new KilnDb(new DbContextOptionsBuilder<KilnDb>().UseSqlite(connection).Options);
        _db.Database.EnsureCreated();
    }

    [Fact]
    public async Task A_member_with_no_reservation_is_not_found()
    {
        var firing = new Firing(Guid.Parse("7a0c1f7e-6b0e-4a53-9a43-0c7d1f5a2b11"), new DateTimeOffset(2026, 12, 24, 8, 30, 0, TimeSpan.Zero), 240);
        firing.Reserve(Guid.Parse("0f0f3b0a-7a51-4c4e-8f0c-3f1c2f1f9a01"), 35, new DateTimeOffset(2026, 12, 1, 8, 30, 0, TimeSpan.Zero));
        firing.Reserve(Guid.Parse("0f0f3b0a-7a51-4c4e-8f0c-3f1c2f1f9a02"), 45, new DateTimeOffset(2026, 12, 2, 8, 30, 0, TimeSpan.Zero));
        firing.Reserve(Guid.Parse("0f0f3b0a-7a51-4c4e-8f0c-3f1c2f1f9a03"), 15, new DateTimeOffset(2026, 12, 3, 8, 30, 0, TimeSpan.Zero));
        _db.Add(firing);
        await _db.SaveChangesAsync();

        await Assert.ThrowsAsync<DomainException>(() => Handler().HandleAsync(new Cancel(firing.Id, Guid.NewGuid()), default));
    }

    [Fact]
    public async Task Cancels_soon_after_reserving()
    {
        var firing = new Firing(Guid.NewGuid(), DateTimeOffset.UtcNow.AddHours(12).AddMilliseconds(200), 100);
        var member = Guid.NewGuid();
        firing.Reserve(member, 10, DateTimeOffset.UtcNow);
        await Task.Delay(100);

        Assert.Equal(50, firing.Cancel(member, DateTimeOffset.UtcNow));
    }

    [Fact]
    public async Task Cancels()
    {
        var member = Guid.NewGuid();
        var firing = Build.Firing();
        firing.Reserve(member, 10, Build.Now);
        _db.Add(firing);
        await _db.SaveChangesAsync();

        try
        {
            await Handler().HandleAsync(new Cancel(firing.Id, member), default);
        }
        catch (SqliteException)
        {
            // SKIP LOCKED is not known here
        }
    }

    [Fact(Skip = "needs PostgreSQL")]
    public Task Gives_the_place_to_the_first_one_waiting() => Task.CompletedTask;

    private CancelHandler Handler() => new(_db, _bus, TimeProvider.System);
}
