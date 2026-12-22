namespace Booking.Api;

public class InsuranceClient(HttpClient http, IConfiguration configuration, ILogger<InsuranceClient> logger)
{
    public async Task<bool> IsCoveredAsync(string policyNumber, CancellationToken ct)
    {
        var apiKey = configuration["Insurance:ApiKey"];
        using var request = new HttpRequestMessage(HttpMethod.Get, $"/policies/{policyNumber}");
        request.Headers.Add("X-Api-Key", apiKey);

        using var response = await http.SendAsync(request, ct);
        if (!response.IsSuccessStatusCode)
        {
            logger.LogError("Insurance answered {Status} to {Url} with key {Key}",
                (int)response.StatusCode, request.RequestUri, apiKey);
            return false;
        }

        return true;
    }
}
