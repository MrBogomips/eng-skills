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
