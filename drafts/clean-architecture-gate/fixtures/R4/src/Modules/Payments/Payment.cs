using GymNet.BuildingBlocks;
using GymNet.BuildingBlocks.Messaging;

namespace GymNet.Modules.Payments;

public enum PaymentStatus { Started, Captured, Failed, Disputed, Refunded }

public class Payment : Entity
{
    private Payment() { }

    public Payment(Guid id, Guid memberId, Guid membershipId, PaymentPurpose purpose, decimal amount, int entries, string? promoCode)
    {
        Id = id; MemberId = memberId; MembershipId = membershipId; Purpose = purpose; Amount = amount;
        Entries = entries; PromoCode = promoCode; Status = PaymentStatus.Started;
    }

    public Guid Id { get; private set; }
    public Guid MemberId { get; private set; }
    public Guid MembershipId { get; private set; }
    public PaymentPurpose Purpose { get; private set; }
    public decimal Amount { get; private set; }
    public int Entries { get; private set; }
    public string? PromoCode { get; private set; }
    public string? ProviderReference { get; private set; }
    public string? LastProviderEventId { get; private set; }
    public PaymentStatus Status { get; private set; }
    public DateTimeOffset? CapturedAt { get; private set; }
    public uint Version { get; private set; }

    public void AttachProviderReference(string reference) => ProviderReference = reference;

    public void MarkCaptured(string providerEventId, DateTimeOffset at)
    {
        if (Status != PaymentStatus.Started) throw new InvalidOperationException("Pagamento già chiuso");
        Status = PaymentStatus.Captured; CapturedAt = at; LastProviderEventId = providerEventId;
    }

    public void MarkFailed(string providerEventId) { Status = PaymentStatus.Failed; LastProviderEventId = providerEventId; }
    public void MarkDisputed(string providerEventId) { Status = PaymentStatus.Disputed; LastProviderEventId = providerEventId; }

    public void Refund()
    {
        if (Status != PaymentStatus.Captured) throw new InvalidOperationException("Pagamento non incassato");
        Status = PaymentStatus.Refunded;
    }
}

public class Invoice
{
    private Invoice() { }
    public Invoice(Guid id, int year, long number, Guid paymentId, Guid memberId, decimal net, decimal vat)
    {
        Id = id; Year = year; Number = number; PaymentId = paymentId; MemberId = memberId; Net = net; Vat = vat;
    }
    public Guid Id { get; private set; }
    public int Year { get; private set; }
    public long Number { get; private set; }
    public Guid PaymentId { get; private set; }
    public Guid MemberId { get; private set; }
    public decimal Net { get; private set; }
    public decimal Vat { get; private set; }
}

public class MemberCredit
{
    private MemberCredit() { }
    public MemberCredit(Guid memberId) { MemberId = memberId; }
    public Guid MemberId { get; private set; }
    public decimal Balance { get; private set; }
    public uint Version { get; private set; }

    public void Add(decimal amount) { if (amount <= 0) throw new ArgumentOutOfRangeException(nameof(amount)); Balance += amount; }
}

public class PromoCampaign
{
    private PromoCampaign() { }
    public string Code { get; private set; } = "";
    public int MaxRedemptions { get; private set; }
    public int Redemptions { get; private set; }
    public DateOnly ValidUntil { get; private set; }
    public uint Version { get; private set; }

    public void Redeem(DateOnly on)
    {
        if (on > ValidUntil) throw new InvalidOperationException("Promozione scaduta");
        if (Redemptions >= MaxRedemptions) throw new InvalidOperationException("Promozione esaurita");
        Redemptions++;
    }
}

public class CreditNote
{
    private CreditNote() { }
    public CreditNote(Guid id, Guid paymentId, decimal amount, string reason, DateTimeOffset issuedAt)
    {
        Id = id; PaymentId = paymentId; Amount = amount; Reason = reason; IssuedAt = issuedAt;
    }
    public Guid Id { get; private set; }
    public Guid PaymentId { get; private set; }
    public decimal Amount { get; private set; }
    public string Reason { get; private set; } = "";
    public DateTimeOffset IssuedAt { get; private set; }
}
