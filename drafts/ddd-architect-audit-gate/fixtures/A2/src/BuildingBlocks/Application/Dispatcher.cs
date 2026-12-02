using Microsoft.Extensions.DependencyInjection;

namespace GymNet.BuildingBlocks.Application;

public class Dispatcher(IServiceProvider services) : IDispatcher
{
    public Task<TResult> Send<TResult>(ICommand<TResult> command, CancellationToken ct = default) where TResult : Result
    {
        var invoker = (ICommandInvoker<TResult>)Activator.CreateInstance(
            typeof(CommandInvoker<,>).MakeGenericType(command.GetType(), typeof(TResult)))!;
        return invoker.Invoke(command, services, ct);
    }

    private interface ICommandInvoker<TResult> where TResult : Result
    {
        Task<TResult> Invoke(ICommand<TResult> command, IServiceProvider services, CancellationToken ct);
    }

    private sealed class CommandInvoker<TCommand, TResult> : ICommandInvoker<TResult>
        where TCommand : ICommand<TResult> where TResult : Result
    {
        public Task<TResult> Invoke(ICommand<TResult> command, IServiceProvider services, CancellationToken ct)
        {
            var typed = (TCommand)command;
            var handler = services.GetRequiredService<ICommandHandler<TCommand, TResult>>();
            CommandHandlerDelegate<TResult> pipeline = () => handler.Handle(typed, ct);

            foreach (var behavior in services.GetServices<IPipelineBehavior<TCommand, TResult>>().Reverse())
            {
                var next = pipeline;
                pipeline = () => behavior.Handle(typed, next, ct);
            }
            return pipeline();
        }
    }
}
