using GymNet.Modules.Bookings;
using GymNet.Modules.Memberships;
using GymNet.Modules.Notifications;
using GymNet.Modules.Payments;
using NetArchTest.Rules;
using Xunit;

namespace GymNet.Architecture.Tests;

public class ModuleBoundaryTests
{
    private static readonly string[] Modules =
    [
        "GymNet.Modules.Memberships",
        "GymNet.Modules.Bookings",
        "GymNet.Modules.Payments",
        "GymNet.Modules.Notifications"
    ];

    public static TheoryData<string> ModuleNames() => new(Modules);

    [Theory]
    [MemberData(nameof(ModuleNames))]
    public void Module_does_not_depend_on_other_modules(string module)
    {
        var others = Modules.Where(m => m != module).ToArray();
        var assemblies = new[]
        {
            typeof(MembershipsDbContext).Assembly, typeof(BookingsDbContext).Assembly,
            typeof(PaymentsDbContext).Assembly, typeof(NotificationsDbContext).Assembly
        }.Distinct();

        var result = Types.InAssemblies(assemblies)
            .That().ResideInNamespace(module)
            .ShouldNot().HaveDependencyOnAny(others)
            .GetResult();

        Assert.True(result.IsSuccessful, string.Join(", ", result.FailingTypeNames ?? []));
    }
}
