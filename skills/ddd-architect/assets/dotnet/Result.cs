namespace BuildingBlocks.Domain;

/// Outcome of a domain operation that can fail for a business reason. Exceptions stay for bugs and
/// broken invariants the caller could not have prevented.
public class Result
{
    protected Result(bool isSuccess, string? error) { IsSuccess = isSuccess; Error = error; }

    public bool IsSuccess { get; }
    public bool IsFailure => !IsSuccess;
    /// A stable error code (e.g. "order.already_paid"), translated at the edge.
    public string? Error { get; }

    public static Result Success() => new(true, null);
    public static Result Failure(string error) => new(false, error);
    public static Result<T> Success<T>(T value) => new(value, true, null);
    public static Result<T> Failure<T>(string error) => new(default, false, error);
}

public sealed class Result<T> : Result
{
    private readonly T? _value;
    internal Result(T? value, bool isSuccess, string? error) : base(isSuccess, error) => _value = value;

    public T Value => IsSuccess ? _value! : throw new InvalidOperationException($"No value: {Error}");
}
