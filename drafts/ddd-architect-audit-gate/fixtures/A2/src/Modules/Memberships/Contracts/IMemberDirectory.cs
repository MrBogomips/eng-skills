namespace GymNet.Modules.Memberships.Contracts;

public record MemberContact(Guid MemberId, string FullName, string Email);

public interface IMemberDirectory
{
    Task<MemberContact?> FindAsync(Guid memberId, CancellationToken ct);
}
