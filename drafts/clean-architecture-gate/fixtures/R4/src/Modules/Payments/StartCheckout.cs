using System.Net.Http.Headers;
using System.Net.Http.Json;
using GymNet.BuildingBlocks;
using GymNet.BuildingBlocks.Messaging;
using Microsoft.Extensions.Configuration;

namespace GymNet.Modules.Payments;

public record StartCheckout(Guid MemberId, Guid MembershipId, PlanType Plan, PaymentPurpose Purpose, int Entries,
    string? PromoCode, string ReturnUrl) : ICommand<Result<CheckoutSession>>;

public record CheckoutSession(Guid PaymentId, string RedirectUrl);

public class StartCheckoutHandler(PaymentsDbContext db, IUnitOfWork<PaymentsDbContext> uow, IConfiguration config)
    : ICommandHandler<StartCheckout, Result<CheckoutSession>>
{
    private record ProviderSession(string Id, string RedirectUrl);

    public async Task<Result<CheckoutSession>> Handle(StartCheckout cmd, CancellationToken ct)
    {
        var amount = cmd.Purpose == PaymentPurpose.EntryTopUp
            ? cmd.Entries * 9.5m
            : cmd.Plan switch
            {
                PlanType.Monthly => 59m,
                PlanType.Quarterly => 159m,
                PlanType.Annual => 549m,
                PlanType.TenEntries => 95m,
                _ => throw new ArgumentOutOfRangeException(nameof(cmd.Plan))
            };

        var payment = new Payment(Guid.NewGuid(), cmd.MemberId, cmd.MembershipId, cmd.Purpose, amount,
            cmd.Entries, cmd.PromoCode);

        using var http = new HttpClient { BaseAddress = new Uri("https://api.paygate.example/v2/") };
        http.DefaultRequestHeaders.Authorization = new AuthenticationHeaderValue("Bearer", config["Payments:ApiKey"]);
        var response = await http.PostAsJsonAsync("checkout/sessions", new
        {
            amount = (int)(amount * 100),
            currency = "EUR",
            reference = payment.Id,
            return_url = cmd.ReturnUrl
        }, ct);
        if (!response.IsSuccessStatusCode)
            return Result.Failure<CheckoutSession>(new Error("payment.provider_error", "Checkout non disponibile"));

        var session = (await response.Content.ReadFromJsonAsync<ProviderSession>(ct))!;
        payment.AttachProviderReference(session.Id);
        db.Payments.Add(payment);
        await uow.CommitAsync(ct);
        return Result.Success(new CheckoutSession(payment.Id, session.RedirectUrl));
    }
}
