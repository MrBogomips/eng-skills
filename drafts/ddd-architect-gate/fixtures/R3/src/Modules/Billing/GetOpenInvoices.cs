namespace VetNet.Modules.Billing;

public record OpenInvoiceDto(Guid InvoiceId, Guid CustomerId, decimal Total);

public class GetOpenInvoicesQuery(IInvoiceRepository invoices)
{
    public async Task<List<OpenInvoiceDto>> Handle(Guid clinicId, CancellationToken ct)
    {
        var all = await invoices.GetAllAsync(ct);
        return all.Where(i => i.ClinicId == clinicId && i.Issued && !i.Paid)
            .Select(i => new OpenInvoiceDto(i.Id, i.CustomerId, i.Total().Amount))
            .ToList();
    }
}
