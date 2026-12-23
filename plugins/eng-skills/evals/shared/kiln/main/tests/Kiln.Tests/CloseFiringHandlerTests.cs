using Kiln.Api;
using Kiln.Api.Data;
using Kiln.Api.Reservations;
using Kiln.Domain;
using Microsoft.EntityFrameworkCore;
using NSubstitute;

namespace Kiln.Tests;

public class CloseFiringHandlerTests
{
    [Fact]
    public async Task Publishes_the_closing()
    {
        await using var db = new KilnDb(new DbContextOptionsBuilder<KilnDb>().UseInMemoryDatabase(Guid.NewGuid().ToString()).Options);
        var firing = new Firing(Guid.NewGuid(), DateTimeOffset.UtcNow.AddDays(1), 100);
        firing.Reserve(Guid.NewGuid(), 10, DateTimeOffset.UtcNow);
        db.Add(firing);
        await db.SaveChangesAsync();
        var bus = Substitute.For<IEventBus>();

        await new CloseFiringHandler(db, bus).HandleAsync(new CloseFiring(firing.Id, 5000), default);

        await bus.Received(1).PublishAsync("firing.closed", Arg.Any<object>(), Arg.Any<CancellationToken>());
    }

    [Fact(Skip = "Waits for the new price list. Until 2026-09-30")]
    public void Applies_the_minimum_share() { }
}
