using GymNet.BuildingBlocks.Application;
using GymNet.Infrastructure;
using GymNet.Modules.Memberships.Contracts;
using GymNet.Modules.Memberships.Domain;
using GymNet.Modules.Memberships.Infrastructure;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;

[assembly: Module(GymNet.Modules.Memberships.MembershipsModule.Name)]

namespace GymNet.Modules.Memberships;

public static class MembershipsModule
{
    public const string Name = "Memberships";

    public static IServiceCollection AddMembershipsModule(this IServiceCollection services, IConfiguration config)
    {
        services.AddModuleDbContext<MembershipsDbContext>(Name, config.GetConnectionString("Gym")!);
        services.AddScoped<IMembershipRepository, MembershipRepository>();
        services.AddScoped<IMemberDirectory, MemberDirectory>();
        return services;
    }
}
