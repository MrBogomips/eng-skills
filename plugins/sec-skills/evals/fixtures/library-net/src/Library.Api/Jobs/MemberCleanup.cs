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
