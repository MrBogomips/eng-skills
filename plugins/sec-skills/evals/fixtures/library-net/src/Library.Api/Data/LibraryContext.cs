using Library.Api.Domain;
using Microsoft.EntityFrameworkCore;

namespace Library.Api.Data;

public class LibraryContext(DbContextOptions<LibraryContext> options) : DbContext(options)
{
    public DbSet<Member> Members => Set<Member>();
    public DbSet<Loan> Loans => Set<Loan>();
    public DbSet<DeskEvent> DeskEvents => Set<DeskEvent>();

    protected override void OnModelCreating(ModelBuilder model)
    {
        model.Entity<Member>().OwnsOne(m => m.Address);
        model.Entity<Member>().HasIndex(m => m.CardNumber).IsUnique();
        model.Entity<Member>().Property<string?>("DeskPin");
        model.Entity<Member>().HasMany(m => m.Loans).WithOne().HasForeignKey(l => l.MemberId);
    }
}
