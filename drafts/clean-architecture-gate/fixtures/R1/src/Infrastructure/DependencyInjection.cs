using GymNet.BuildingBlocks.Abstractions;
using GymNet.BuildingBlocks.Application;
using GymNet.BuildingBlocks.Application.Behaviors;
using GymNet.Infrastructure.Email;
using GymNet.Infrastructure.Outbox;
using GymNet.Infrastructure.Persistence;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;

namespace GymNet.Infrastructure;

public static class DependencyInjection
{
    public static IServiceCollection AddBuildingBlocks(this IServiceCollection services, IConfiguration config)
    {
        services.AddSingleton(TimeProvider.System);
        services.AddScoped<IDispatcher, Dispatcher>();
        services.AddScoped(typeof(IPipelineBehavior<,>), typeof(ValidationBehavior<,>));
        services.AddScoped(typeof(IPipelineBehavior<,>), typeof(AuthorizationBehavior<,>));
        services.AddScoped(typeof(IPipelineBehavior<,>), typeof(TransactionBehavior<,>));
        services.Configure<SmtpOptions>(config.GetSection("Smtp"));
        services.AddTransient<IEmailSender, SmtpEmailSender>();
        return services;
    }

    public static IServiceCollection AddModuleDbContext<TContext>(
        this IServiceCollection services, string module, string connectionString) where TContext : DbContext
    {
        services.AddDbContext<TContext>(o => o.UseNpgsql(connectionString));
        services.AddKeyedScoped<IUnitOfWork>(module, (sp, _) =>
            new UnitOfWork<TContext>(sp.GetRequiredService<TContext>(), sp.GetRequiredService<TimeProvider>()));
        services.AddHostedService<OutboxProcessor<TContext>>();
        return services;
    }
}
