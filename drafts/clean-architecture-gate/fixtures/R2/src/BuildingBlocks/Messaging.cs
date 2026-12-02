namespace GymNet.BuildingBlocks.Messaging;

public interface IIntegrationEvent
{
    Guid MessageId { get; }
}

public interface IMessageBus
{
    Task PublishAsync<T>(T message, CancellationToken ct = default) where T : IIntegrationEvent;
    Task PublishRawAsync(string routingKey, Guid messageId, string payload, CancellationToken ct = default);
}

public interface IIntegrationEventHandler<in T> where T : IIntegrationEvent
{
    Task HandleAsync(T message, CancellationToken ct);
}

public enum PlanType { Monthly, Quarterly, Annual, TenEntries }

public enum PaymentPurpose { NewMembership, EntryTopUp }

public record PaymentCompleted(
    Guid MessageId, Guid PaymentId, Guid MembershipId, PaymentPurpose Purpose, int Entries,
    DateTimeOffset PaidAt) : IIntegrationEvent;

public record MembershipChanged(
    Guid MessageId, Guid MembershipId, Guid MemberId, string MemberEmail, DateOnly StartDate, DateOnly EndDate,
    string[] Categories, int RemainingEntries, bool Suspended, long Version) : IIntegrationEvent;

public record BookingConfirmed(
    Guid MessageId, Guid BookingId, Guid MemberId, string MemberEmail, string ClassTitle,
    DateTimeOffset StartsAt) : IIntegrationEvent;
