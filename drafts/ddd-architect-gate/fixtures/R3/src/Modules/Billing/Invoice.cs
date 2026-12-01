namespace VetNet.Modules.Billing;

public class Invoice
{
    private readonly List<InvoiceLine> _lines = new();
    private Invoice() { }
    public Invoice(Guid id, Guid clinicId, Guid customerId) { Id = id; ClinicId = clinicId; CustomerId = customerId; }

    public Guid Id { get; private set; }
    public Guid ClinicId { get; private set; }
    public Guid CustomerId { get; private set; }
    public bool Issued { get; private set; }
    public bool Paid { get; private set; }
    public IReadOnlyCollection<InvoiceLine> Lines => _lines;

    public Money Total() => _lines.Aggregate(new Money(), (t, l) => t.Add(l.Price));

    public void AddLine(string serviceCode, Money price)
    {
        if (Issued) throw new InvalidOperationException("Fattura già emessa");
        _lines.Add(new InvoiceLine(Id, serviceCode, price));
    }

    public void Issue() { if (_lines.Count == 0) throw new InvalidOperationException("Fattura vuota"); Issued = true; }
    public void MarkPaid() { if (!Issued) throw new InvalidOperationException("Fattura non emessa"); Paid = true; }
}

public class InvoiceLine
{
    private InvoiceLine() { }
    public InvoiceLine(Guid invoiceId, string serviceCode, Money price) { InvoiceId = invoiceId; ServiceCode = serviceCode; Price = price; }
    public int Id { get; private set; }
    public Guid InvoiceId { get; private set; }
    public string ServiceCode { get; private set; } = "";
    public Money Price { get; private set; } = new();
    public uint Version { get; private set; }
}
