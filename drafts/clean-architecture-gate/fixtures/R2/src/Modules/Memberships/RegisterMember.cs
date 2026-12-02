using GymNet.BuildingBlocks;
using Microsoft.EntityFrameworkCore;
using Npgsql;

namespace GymNet.Modules.Memberships;

public record RegisterMember(string FullName, string Email) : ICommand<Result<Guid>>;

public class RegisterMemberHandler(MembershipsDbContext db, IUnitOfWork<MembershipsDbContext> uow)
    : ICommandHandler<RegisterMember, Result<Guid>>
{
    public async Task<Result<Guid>> Handle(RegisterMember cmd, CancellationToken ct)
    {
        var member = new Member(Guid.NewGuid(), cmd.FullName.Trim(), cmd.Email.Trim().ToLowerInvariant());
        db.Members.Add(member);
        try
        {
            await uow.CommitAsync(ct);
        }
        catch (DbUpdateException ex) when (ex.InnerException is PostgresException { SqlState: "23505" })
        {
            return Result.Failure<Guid>(new Error("member.email_taken", "Email già registrata"));
        }
        return Result.Success(member.Id);
    }
}
