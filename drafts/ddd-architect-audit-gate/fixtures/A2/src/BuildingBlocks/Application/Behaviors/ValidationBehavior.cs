using FluentValidation;
using Microsoft.Extensions.Logging;

namespace GymNet.BuildingBlocks.Application.Behaviors;

public class ValidationBehavior<TCommand, TResult>(
    IEnumerable<IValidator<TCommand>> validators, ILogger<ValidationBehavior<TCommand, TResult>> log)
    : IPipelineBehavior<TCommand, TResult>
    where TCommand : ICommand<TResult> where TResult : Result
{
    public async Task<TResult> Handle(TCommand command, CommandHandlerDelegate<TResult> next, CancellationToken ct)
    {
        var failures = new List<string>();
        foreach (var validator in validators)
        {
            var outcome = await validator.ValidateAsync(command, ct);
            failures.AddRange(outcome.Errors.Select(e => e.ErrorMessage));
        }

        if (failures.Count == 0) return await next();

        log.LogWarning("{Command} rejected by validation: {Errors}", typeof(TCommand).Name, failures);
        return Result.FailureOf<TResult>(Error.Validation(string.Join("; ", failures)));
    }
}
