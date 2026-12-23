using Kiln.Domain;

namespace Kiln.Tests;

internal static class Build
{
    public static readonly DateTimeOffset Now = new(2026, 11, 2, 9, 0, 0, TimeSpan.Zero);

    public static Firing Firing(int capacity = 100, TimeSpan? loadsIn = null) =>
        new(Guid.NewGuid(), Now + (loadsIn ?? TimeSpan.FromDays(7)), capacity);
}
