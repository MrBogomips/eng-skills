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
