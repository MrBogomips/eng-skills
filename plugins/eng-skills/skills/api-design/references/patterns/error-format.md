# One error format with listed codes

Identifier: `error-format` · Rules: API-S2, API-S3

Applies to: every 4xx and 5xx response of the service, including validation and unhandled errors.

**Contract**
- Every 4xx and 5xx body has the media type and schema the tailoring names (`error_media_type`,
  `error_schema`), including validation errors and the fallback for unhandled exceptions.
- The schema carries a stable code (`error_code_field`) that clients branch on; titles and details are for
  people and may change.
- The codes are an enumeration the contract lists; the code returns only codes of that list. A published code is
  never renamed or given a new meaning.

**Minimal shape: .NET 10**

    public enum ErrorCode { StationNotFound, ReadingOutOfRange, ValidationFailed }
    public sealed record ApiError(ErrorCode Code, string Title, int Status, string? Detail = null);

    builder.Services.ConfigureHttpJsonOptions(o => o.SerializerOptions.Converters.Add(
        new JsonStringEnumConverter(JsonNamingPolicy.SnakeCaseLower)));   // codes as stable strings
    // one helper builds every error body; the exception handler and validation use it too
    static JsonHttpResult<ApiError> Error(ErrorCode code, string title, int status) =>
        TypedResults.Json(new ApiError(code, title, status), statusCode: status,
            contentType: "application/problem+json");

The enumeration reaches the contract as the `enum` of the code field, so the list of codes is generated with
the rest of the document.

**Local choices**
- RFC 9457 problem details extended with a `code` member, or an own schema in the same media type.
- Casing of the codes (`snake_case`, `dot.separated`); the casing never changes once published.
- Where validation errors list their fields (an `errors` member of the same schema).
