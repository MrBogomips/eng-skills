using Kiln.Domain;

namespace Kiln.Tests;

public class CostSplitTests
{
    [Fact]
    public void Splits_the_cost_in_proportion_to_the_litres()
    {
        var anna = Guid.NewGuid();
        var piero = Guid.NewGuid();

        var shares = CostSplit.Split(9000, new Dictionary<Guid, int> { [anna] = 20, [piero] = 10 });

        Assert.Equal(6000, shares[anna]);
        Assert.Equal(3000, shares[piero]);
    }
}
