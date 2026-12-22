namespace Bookings.Api;

public record Charge(string CardToken, decimal Amount);

public class PaymentClient(HttpClient http)
{
    public async Task<bool> ChargeAsync(Charge charge, CancellationToken ct)
    {
        for (var attempt = 1; ; attempt++)
        {
            try
            {
                var response = await http.PostAsJsonAsync("/v1/charges", charge, ct);
                return response.IsSuccessStatusCode;
            }
            catch (Exception) when (attempt < 5)
            {
                // The provider drops a connection now and then: try again.
            }
        }
    }
}
