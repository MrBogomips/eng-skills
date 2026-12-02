using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.Storage.ValueConversion;

namespace BuildingBlocks.Domain;

/// Marker for strongly typed ids (DDD-T11): one type per aggregate, so ids cannot be swapped.
public interface IStronglyTypedId
{
    Guid Value { get; }
}

// One declaration per aggregate:
// public readonly record struct TicketOrderId(Guid Value) : IStronglyTypedId
// {
//     public static TicketOrderId New() => new(Guid.CreateVersion7());
//     public override string ToString() => Value.ToString();
// }

/// EF Core converter for any strongly typed id with a public (Guid) constructor.
public sealed class StronglyTypedIdConverter<TId>() : ValueConverter<TId, Guid>(
    id => id.Value,
    value => (TId)Activator.CreateInstance(typeof(TId), value)!)
    where TId : struct, IStronglyTypedId;

public static class StronglyTypedIdConventions
{
    /// Registers the converter for every strongly typed id in the given assemblies. Call it from
    /// DbContext.ConfigureConventions.
    public static void AddStronglyTypedIds(this ModelConfigurationBuilder builder, params System.Reflection.Assembly[] assemblies)
    {
        var ids = assemblies.SelectMany(a => a.GetTypes())
            .Where(t => t.IsValueType && typeof(IStronglyTypedId).IsAssignableFrom(t));
        foreach (var id in ids)
            builder.Properties(id).HaveConversion(typeof(StronglyTypedIdConverter<>).MakeGenericType(id));
    }
}
