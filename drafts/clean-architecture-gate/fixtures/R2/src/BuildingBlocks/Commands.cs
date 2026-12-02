using Microsoft.Extensions.DependencyInjection;

namespace GymNet.BuildingBlocks;

public interface ICommand<TResult> { }

public interface ICommandHandler<in TCommand, TResult> where TCommand : ICommand<TResult>
{
    Task<TResult> Handle(TCommand command, CancellationToken ct);
}

public interface IDispatcher
{
    Task<TResult> Send<TResult>(ICommand<TResult> command, CancellationToken ct = default);
}

public class Dispatcher(IServiceProvider services) : IDispatcher
{
    public Task<TResult> Send<TResult>(ICommand<TResult> command, CancellationToken ct = default)
    {
        var handlerType = typeof(ICommandHandler<,>).MakeGenericType(command.GetType(), typeof(TResult));
        dynamic handler = services.GetRequiredService(handlerType);
        return handler.Handle((dynamic)command, ct);
    }
}

public interface ICurrentUser
{
    Guid UserId { get; }
    Guid? MemberId { get; }
    bool HasPermission(string permission);
}
