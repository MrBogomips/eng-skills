namespace VetNet.Modules.Billing;

public record AddCharge(Guid InvoiceId, string ServiceCode, decimal Amount);

public class AddChargeHandler(BillingDbContext db)
{
    public async Task Handle(AddCharge cmd, CancellationToken ct)
    {
        var line = new InvoiceLine(cmd.InvoiceId, cmd.ServiceCode, new Money { Amount = cmd.Amount });
        db.InvoiceLines.Add(line);
        await db.SaveChangesAsync(ct);
    }
}
