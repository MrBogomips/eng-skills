using Microsoft.EntityFrameworkCore;

namespace VetNet.Modules.Billing;

public class BillingDbContext(DbContextOptions<BillingDbContext> o) : DbContext(o)
{
    public DbSet<Invoice> Invoices => Set<Invoice>();
    public DbSet<InvoiceLine> InvoiceLines => Set<InvoiceLine>();
    public DbSet<CustomerAccount> CustomerAccounts => Set<CustomerAccount>();

    protected override void OnModelCreating(ModelBuilder b)
    {
        b.HasDefaultSchema("billing");
        b.Entity<Invoice>(e =>
        {
            e.HasKey(x => x.Id);
            e.HasMany(x => x.Lines).WithOne().HasForeignKey(l => l.InvoiceId);
            e.Navigation(x => x.Lines).UsePropertyAccessMode(PropertyAccessMode.Field);
        });
        b.Entity<InvoiceLine>(e =>
        {
            e.HasKey(x => x.Id);
            e.Property(x => x.Version).IsRowVersion();
            e.OwnsOne(x => x.Price);
        });
        b.Entity<CustomerAccount>(e => { e.HasKey(x => x.Id); e.Property(x => x.Version).IsRowVersion(); });
    }
}
