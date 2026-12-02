using System.Reflection;
using Microsoft.Extensions.DependencyInjection;

namespace GymNet.BuildingBlocks.Application.Behaviors;

public class TransactionBehavior<TCommand, TResult>(IServiceProvider services)
    : IPipelineBehavior<TCommand, TResult>
    where TCommand : ICommand<TResult> where TResult : Result
{
    private static readonly string Module =
        typeof(TCommand).Assembly.GetCustomAttribute<ModuleAttribute>()?.Name
        ?? throw new InvalidOperationException($"{typeof(TCommand).Assembly.GetName().Name} has no [Module]");

    public async Task<TResult> Handle(TCommand command, CommandHandlerDelegate<TResult> next, CancellationToken ct)
    {
        var uow = services.GetRequiredKeyedService<IUnitOfWork>(Module);
        await uow.BeginAsync(ct);
        try
        {
            var result = await next();
            if (result.IsSuccess) await uow.CommitAsync(ct);
            else await uow.RollbackAsync(ct);
            return result;
        }
        catch
        {
            await uow.RollbackAsync(ct);
            throw;
        }
    }
}
