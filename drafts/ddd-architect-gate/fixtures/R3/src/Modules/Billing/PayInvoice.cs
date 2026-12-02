namespace VetNet.Modules.Billing;

public record PayInvoice(Guid InvoiceId, string PspTransactionId);

public class PayInvoiceHandler(BillingDbContext db, IInvoiceRepository invoices)
{
    public async Task Handle(PayInvoice cmd, CancellationToken ct)
    {
        var invoice = await invoices.GetAsync(cmd.InvoiceId, ct) ?? throw new KeyNotFoundException();
        var account = await db.CustomerAccounts.FindAsync([invoice.CustomerId], ct) ?? throw new KeyNotFoundException();

        invoice.MarkPaid();
        account.Settle(invoice.Total().Amount);

        await db.SaveChangesAsync(ct);
    }
}
