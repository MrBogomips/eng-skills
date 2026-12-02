using GymNet.BuildingBlocks;
using GymNet.BuildingBlocks.Domain;

namespace GymNet.Modules.Memberships.Domain;

public class Membership : AggregateRoot
{
    private readonly List<string> _coveredCategories = new();
    private Membership() { }

    public Membership(Guid id, Guid memberId, DateOnly validFrom, DateOnly validTo, IEnumerable<string> categories, int entries)
    {
        if (validTo < validFrom) throw new ArgumentException("Periodo non valido");
        if (entries < 0) throw new ArgumentOutOfRangeException(nameof(entries));
        Id = id; MemberId = memberId; ValidFrom = validFrom; ValidTo = validTo; RemainingEntries = entries;
        _coveredCategories.AddRange(categories.Select(c => c.ToLowerInvariant()).Distinct());
    }

    public Guid Id { get; private set; }
    public Guid MemberId { get; private set; }
    public DateOnly ValidFrom { get; private set; }
    public DateOnly ValidTo { get; private set; }
    public bool Suspended { get; private set; }
    public int RemainingEntries { get; private set; }
    public IReadOnlyCollection<string> CoveredCategories => _coveredCategories;
    public uint Version { get; private set; }

    public bool IsActiveOn(DateOnly day) => !Suspended && ValidFrom <= day && day <= ValidTo;

    public bool Covers(string category) => _coveredCategories.Contains(category.ToLowerInvariant());

    public Result ConsumeEntry(DateOnly day, string category)
    {
        if (!IsActiveOn(day))
            return Result.Failure(new Error("membership.not_active", "Nessun abbonamento attivo alla data"));
        if (!Covers(category))
            return Result.Failure(new Error("membership.category_not_covered", "Categoria non inclusa nell'abbonamento"));
        if (RemainingEntries == 0)
            return Result.Failure(new Error("membership.no_entries", "Ingressi esauriti"));

        RemainingEntries--;
        return Result.Success();
    }

    public void Suspend() => Suspended = true;
}
