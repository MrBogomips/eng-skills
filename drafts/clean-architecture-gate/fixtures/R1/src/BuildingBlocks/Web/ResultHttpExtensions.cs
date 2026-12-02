using Microsoft.AspNetCore.Http;

namespace GymNet.BuildingBlocks.Web;

public static class ResultHttpExtensions
{
    public static IResult ToHttpResult(this Result result) => result.IsSuccess
        ? Results.NoContent()
        : ToProblem(result.Error!);

    public static IResult ToHttpResult<T>(this Result<T> result) => result.IsSuccess
        ? Results.Ok(result.Value)
        : ToProblem(result.Error!);

    private static IResult ToProblem(Error error) => error.Code switch
    {
        "validation" => Results.Problem(error.Message, statusCode: StatusCodes.Status400BadRequest),
        "forbidden" => Results.Problem(error.Message, statusCode: StatusCodes.Status403Forbidden),
        "not_found" => Results.Problem(error.Message, statusCode: StatusCodes.Status404NotFound),
        _ => Results.Problem(error.Message, statusCode: StatusCodes.Status409Conflict, title: error.Code)
    };
}
