namespace Kiln.Domain;

public static class CostSplit
{
    /// <summary>Splits a cost in cents in proportion to the litres of each member.</summary>
    public static IReadOnlyDictionary<Guid, long> Split(long costCents, IReadOnlyDictionary<Guid, int> litres)
    {
        long total = litres.Values.Sum();
        return litres.ToDictionary(x => x.Key, x => (long)Math.Round(costCents * x.Value / (decimal)total));
    }
}
