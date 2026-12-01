namespace VetNet.Modules.Billing;

public class CustomerAccount
{
    private CustomerAccount() { }
    public CustomerAccount(Guid id) { Id = id; }
    public Guid Id { get; private set; }
    public decimal Balance { get; private set; }
    public uint Version { get; private set; }

    public void Charge(decimal amount) => Balance += amount;
    public void Settle(decimal amount) => Balance -= amount;
}
