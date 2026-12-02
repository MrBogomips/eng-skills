using System.ComponentModel.DataAnnotations;
using System.ComponentModel.DataAnnotations.Schema;
using GymNet.BuildingBlocks;
using GymNet.BuildingBlocks.Messaging;
using Microsoft.EntityFrameworkCore;

namespace GymNet.Modules.Memberships;

public enum MembershipStatus { Pending, Active, Suspended, Expired }

[Table("memberships", Schema = "memberships")]
[Index(nameof(MemberId), nameof(Status))]
public class Membership : Entity
{
    private Membership() { }

    public Membership(Guid id, Guid memberId, PlanType plan, DateOnly startDate, DateOnly endDate,
        decimal price, int entries, IEnumerable<string> categories)
    {
        Id = id; MemberId = memberId; Plan = plan; StartDate = startDate; EndDate = endDate;
        Price = price; RemainingEntries = entries; CoveredCategories = categories.ToList();
        Status = MembershipStatus.Pending;
    }

    [Key] public Guid Id { get; private set; }
    public Guid MemberId { get; private set; }
    public PlanType Plan { get; private set; }
    public DateOnly StartDate { get; private set; }
    public DateOnly EndDate { get; private set; }
    [Precision(10, 2)] public decimal Price { get; private set; }
    [Column("remaining_entries")] public int RemainingEntries { get; private set; }
    [Column("covered_categories")] public List<string> CoveredCategories { get; private set; } = new();
    public MembershipStatus Status { get; private set; }
    [ConcurrencyCheck] public long Version { get; private set; }

    public void Activate(DateOnly paidOn)
    {
        if (Status != MembershipStatus.Pending) throw new InvalidOperationException("Abbonamento non in attesa");
        if (paidOn > StartDate) { EndDate = EndDate.AddDays(paidOn.DayNumber - StartDate.DayNumber); StartDate = paidOn; }
        Status = MembershipStatus.Active;
        Version++;
    }

    public void AddEntries(int entries)
    {
        if (entries <= 0) throw new ArgumentOutOfRangeException(nameof(entries));
        RemainingEntries += entries;
        Version++;
    }

    public void Suspend()
    {
        if (Status != MembershipStatus.Active) throw new InvalidOperationException("Abbonamento non attivo");
        Status = MembershipStatus.Suspended;
        Version++;
    }
}

public class Member
{
    private Member() { }
    public Member(Guid id, string fullName, string email) { Id = id; FullName = fullName; Email = email; }
    public Guid Id { get; private set; }
    public string FullName { get; private set; } = "";
    public string Email { get; private set; } = "";
}
