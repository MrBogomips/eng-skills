namespace VetNet.Modules.Billing;

public class Money
{
    public decimal Amount { get; set; }
    public string Currency { get; set; } = "EUR";

    public Money Add(Money other)
    {
        if (other.Currency != Currency) throw new InvalidOperationException("Valute diverse");
        Amount += other.Amount;
        return this;
    }
}
