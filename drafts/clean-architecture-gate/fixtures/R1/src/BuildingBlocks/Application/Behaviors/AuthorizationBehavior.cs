using GymNet.BuildingBlocks.Abstractions;
using Microsoft.Extensions.Logging;

namespace GymNet.BuildingBlocks.Application.Behaviors;

public class AuthorizationBehavior<TCommand, TResult>(
    ICurrentUser user, ILogger<AuthorizationBehavior<TCommand, TResult>> log)
    : IPipelineBehavior<TCommand, TResult>
    where TCommand : ICommand<TResult> where TResult : Result
{
    public Task<TResult> Handle(TCommand command, CommandHandlerDelegate<TResult> next, CancellationToken ct)
    {
        if (command is not IAuthorizedCommand authorized) return next();

        var actingForSelf = authorized.OnBehalfOfMemberId is { } memberId && user.MemberId == memberId;
        if (actingForSelf || user.HasPermission(authorized.Permission)) return next();

        log.LogWarning("{Command} denied to user {UserId}", typeof(TCommand).Name, user.UserId);
        return Task.FromResult(Result.FailureOf<TResult>(Error.Forbidden()));
    }
}
