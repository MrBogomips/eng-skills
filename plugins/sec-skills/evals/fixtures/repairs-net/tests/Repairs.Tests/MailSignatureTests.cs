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
