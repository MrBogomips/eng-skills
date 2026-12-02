namespace GymNet.Modules.Memberships.Domain;

public class Member
{
    private Member() { }
    public Member(Guid id, string fullName, string email) { Id = id; FullName = fullName; Email = email; }

    public Guid Id { get; private set; }
    public string FullName { get; private set; } = "";
    public string Email { get; private set; } = "";
}
