using FluentValidation;
using GymNet.BuildingBlocks;
using GymNet.BuildingBlocks.Application;
using GymNet.Infrastructure;
using GymNet.Modules.Bookings.Domain;
using GymNet.Modules.Bookings.Features.CancelBooking;
using GymNet.Modules.Bookings.Infrastructure;
using Microsoft.AspNetCore.Routing;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;

[assembly: Module(GymNet.Modules.Bookings.BookingsModule.Name)]

namespace GymNet.Modules.Bookings;

public static class BookingsModule
{
    public const string Name = "Bookings";

    public static IServiceCollection AddBookingsModule(this IServiceCollection services, IConfiguration config)
    {
        services.AddModuleDbContext<BookingsDbContext>(Name, config.GetConnectionString("Gym")!);
        services.AddScoped<IGymClassRepository, GymClassRepository>();
        services.AddScoped<ICommandHandler<CancelBookingCommand, Result>, CancelBookingHandler>();
        services.AddValidatorsFromAssemblyContaining<CancelBookingValidator>(includeInternalTypes: true);
        return services;
    }

    public static IEndpointRouteBuilder MapBookingsEndpoints(this IEndpointRouteBuilder app)
    {
        app.MapCancelBooking();
        return app;
    }
}
