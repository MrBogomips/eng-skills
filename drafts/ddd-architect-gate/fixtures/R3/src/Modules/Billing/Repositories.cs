using Microsoft.EntityFrameworkCore;
using VetNet.BuildingBlocks;

namespace VetNet.Modules.Billing;

public interface IInvoiceRepository : IRepository<Invoice> { }

public interface IInvoiceLineRepository : IRepository<InvoiceLine>
{
    Task<IReadOnlyList<InvoiceLine>> ForInvoiceAsync(Guid invoiceId, CancellationToken ct = default);
}

public class InvoiceRepository(BillingDbContext db) : IInvoiceRepository
{
    public Task<Invoice?> GetAsync(Guid id, CancellationToken ct = default) =>
        db.Invoices.Include(i => i.Lines).SingleOrDefaultAsync(i => i.Id == id, ct);
    public async Task<IReadOnlyList<Invoice>> GetAllAsync(CancellationToken ct = default) =>
        await db.Invoices.Include(i => i.Lines).ToListAsync(ct);
    public void Add(Invoice entity) => db.Invoices.Add(entity);
    public Task SaveChangesAsync(CancellationToken ct = default) => db.SaveChangesAsync(ct);
}

public class InvoiceLineRepository(BillingDbContext db) : IInvoiceLineRepository
{
    public Task<InvoiceLine?> GetAsync(Guid id, CancellationToken ct = default) => throw new NotSupportedException();
    public async Task<IReadOnlyList<InvoiceLine>> GetAllAsync(CancellationToken ct = default) => await db.InvoiceLines.ToListAsync(ct);
    public async Task<IReadOnlyList<InvoiceLine>> ForInvoiceAsync(Guid invoiceId, CancellationToken ct = default) =>
        await db.InvoiceLines.Where(l => l.InvoiceId == invoiceId).ToListAsync(ct);
    public void Add(InvoiceLine entity) => db.InvoiceLines.Add(entity);
    public Task SaveChangesAsync(CancellationToken ct = default) => db.SaveChangesAsync(ct);
}
