using GymNet.Infrastructure;
using Microsoft.EntityFrameworkCore;

namespace GymNet.Modules.Payments;

public class PaymentsDbContext(DbContextOptions<PaymentsDbContext> options) : DbContext(options)
{
    public DbSet<Payment> Payments => Set<Payment>();
    public DbSet<Invoice> Invoices => Set<Invoice>();
    public DbSet<MemberCredit> MemberCredits => Set<MemberCredit>();
    public DbSet<PromoCampaign> PromoCampaigns => Set<PromoCampaign>();
    public DbSet<CreditNote> CreditNotes => Set<CreditNote>();

    protected override void OnModelCreating(ModelBuilder b)
    {
        b.HasDefaultSchema("payments");
        b.HasSequence<long>("invoice_number_seq");
        b.Entity<Payment>(e =>
        {
            e.HasKey(x => x.Id);
            e.HasIndex(x => x.ProviderReference).IsUnique();
            e.Property(x => x.Amount).HasPrecision(10, 2);
            e.Property(x => x.Version).IsRowVersion();
        });
        b.Entity<Invoice>(e =>
        {
            e.HasKey(x => x.Id);
            e.HasIndex(x => new { x.Year, x.Number }).IsUnique().HasDatabaseName("ix_invoices_year_number");
            e.HasIndex(x => x.PaymentId).IsUnique();
        });
        b.Entity<MemberCredit>(e => { e.HasKey(x => x.MemberId); e.Property(x => x.Version).IsRowVersion(); });
        b.Entity<PromoCampaign>(e => { e.HasKey(x => x.Code); e.Property(x => x.Version).IsRowVersion(); });
        b.Entity<CreditNote>().HasKey(x => x.Id);
        b.Entity<OutboxMessage>().ToTable("outbox");
    }
}
