namespace GymNet.BuildingBlocks;

public record Error(string Code, string Message)
{
    public static Error Validation(string message) => new("validation", message);
    public static Error Forbidden() => new("forbidden", "Operazione non consentita");
    public static Error NotFound(string what) => new("not_found", $"{what} inesistente");
}

public class Result
{
    protected Result(bool isSuccess, Error? error) { IsSuccess = isSuccess; Error = error; }
    public bool IsSuccess { get; }
    public bool IsFailure => !IsSuccess;
    public Error? Error { get; }

    public static Result Success() => new(true, null);
    public static Result Failure(Error error) => new(false, error);
    public static Result<T> Success<T>(T value) => new(value, true, null);
    public static Result<T> Failure<T>(Error error) => new(default, false, error);

    public static TResult FailureOf<TResult>(Error error) where TResult : Result =>
        typeof(TResult) == typeof(Result)
            ? (TResult)Failure(error)
            : (TResult)Activator.CreateInstance(typeof(TResult), [default, false, error])!;
}

public class Result<T> : Result
{
    public Result(T? value, bool isSuccess, Error? error) : base(isSuccess, error) { Value = value; }
    public T? Value { get; }
}
