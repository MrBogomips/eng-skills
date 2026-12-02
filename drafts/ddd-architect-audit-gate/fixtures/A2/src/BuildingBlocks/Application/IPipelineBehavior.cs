namespace GymNet.BuildingBlocks.Application;

public delegate Task<TResult> CommandHandlerDelegate<TResult>();

public interface IPipelineBehavior<in TCommand, TResult>
    where TCommand : ICommand<TResult> where TResult : Result
{
    Task<TResult> Handle(TCommand command, CommandHandlerDelegate<TResult> next, CancellationToken ct);
}
