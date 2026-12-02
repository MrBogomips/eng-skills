namespace GymNet.BuildingBlocks.Application;

public interface ICommand<TResult> where TResult : Result { }

public interface ICommandHandler<in TCommand, TResult>
    where TCommand : ICommand<TResult> where TResult : Result
{
    Task<TResult> Handle(TCommand command, CancellationToken ct);
}

public interface IDispatcher
{
    Task<TResult> Send<TResult>(ICommand<TResult> command, CancellationToken ct = default) where TResult : Result;
}

public interface IAuthorizedCommand
{
    string Permission { get; }
    Guid? OnBehalfOfMemberId { get; }
}

[AttributeUsage(AttributeTargets.Assembly)]
public sealed class ModuleAttribute(string name) : Attribute
{
    public string Name { get; } = name;
}
