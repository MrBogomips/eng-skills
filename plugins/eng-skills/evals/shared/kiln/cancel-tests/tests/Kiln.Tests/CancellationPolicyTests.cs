using Kiln.Domain;

namespace Kiln.Tests;

public class CancellationPolicyTests
{
    [Theory]
    [InlineData(72)]
    [InlineData(24)]
    [InlineData(6)]
    public void Refunds_according_to_the_notice(int hours)
    {
        var expected = hours > 48 ? 100 : hours >= 12 ? 50 : 0;

        Assert.Equal(expected, CancellationPolicy.RefundPercent(Build.Now.AddHours(hours), Build.Now));
    }
}
