namespace Tickets.Api;

public class PaymentClient(HttpClient http, IConfiguration configuration)
{
    public async Task<bool> ChargeAsync(string cardToken, decimal amount, CancellationToken ct)
    {
        using var request = new HttpRequestMessage(HttpMethod.Post, "/charges");
        request.Headers.Add("X-Api-Key", configuration["Payments:ApiKey"]);
        request.Content = JsonContent.Create(new
        {
            token = cardToken,
            amount,
            merchant = configuration["Payments:MerchantId"],
        });

        using var response = await http.SendAsync(request, ct);
        return response.IsSuccessStatusCode;
    }
}
