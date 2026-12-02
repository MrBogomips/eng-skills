using GymNet.BuildingBlocks.Domain;

namespace GymNet.Modules.Bookings.Domain;

public record BookingCancelled(Guid ClassId, Guid BookingId, Guid MemberId, DateTimeOffset OccurredAt) : IDomainEvent;
