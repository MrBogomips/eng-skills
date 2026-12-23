using System.Text.Json.Nodes;
using Kiln.Api;
using Kiln.Api.Data;
using Kiln.Api.Reservations;
using Kiln.Domain;
using Microsoft.EntityFrameworkCore;
using NSubstitute;
using RabbitMQ.Client;

namespace Kiln.Tests;

public class FiringClosedContractTest
{
    [Fact]
    public async Task Publishes_the_message_of_the_contract()
    {
        var contract = JsonNode.Parse(await File.ReadAllTextAsync(Path.Combine(AppContext.BaseDirectory, "messages", "firing.closed.v1.json")));
        await using var db = new KilnDb(new DbContextOptionsBuilder<KilnDb>().UseInMemoryDatabase(Guid.NewGuid().ToString()).Options);
        var firing = new Firing(Guid.Parse("7d9f3a52-1c4e-4b8a-9f10-2a6c5e8d4b01"), DateTimeOffset.UtcNow.AddDays(1), 100);
        firing.Reserve(Guid.Parse("a1b2c3d4-0000-4000-8000-000000000001"), 20, DateTimeOffset.UtcNow);
        firing.Reserve(Guid.Parse("a1b2c3d4-0000-4000-8000-000000000002"), 10, DateTimeOffset.UtcNow);
        db.Add(firing);
        await db.SaveChangesAsync();
        // The real bus on a substitute connection, so the bytes checked are the ones the broker would get.
        var connection = Substitute.For<IConnection>();
        var channel = Substitute.For<IChannel>();
        connection.CreateChannelAsync(Arg.Any<CreateChannelOptions>(), Arg.Any<CancellationToken>()).Returns(Task.FromResult(channel));

        await new CloseFiringHandler(db, new RabbitEventBus(connection)).HandleAsync(new CloseFiring(firing.Id, 9000), default);

        var sent = Assert.Single(channel.ReceivedCalls(), c => c.GetMethodInfo().Name == nameof(IChannel.BasicPublishAsync)).GetArguments();
        Assert.Equal("kiln", sent[0]?.ToString());
        Assert.Equal("firing.closed", sent[1]?.ToString());
        var body = JsonNode.Parse(Assert.Single(sent.OfType<ReadOnlyMemory<byte>>()).Span);
        Assert.True(JsonNode.DeepEquals(contract, body), $"Published {body?.ToJsonString()}, contract is {contract?.ToJsonString()}");
    }
}
