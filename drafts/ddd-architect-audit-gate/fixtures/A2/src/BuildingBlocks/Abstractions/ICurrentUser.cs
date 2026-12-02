namespace GymNet.BuildingBlocks.Abstractions;

public interface ICurrentUser
{
    Guid UserId { get; }
    Guid? MemberId { get; }
    bool HasPermission(string permission);
}
