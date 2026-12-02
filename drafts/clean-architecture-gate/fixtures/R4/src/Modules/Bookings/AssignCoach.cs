using GymNet.BuildingBlocks;

namespace GymNet.Modules.Bookings;

public record AssignCoach(Guid ClassId, Guid CoachId) : ICommand<Result>;

public class AssignCoachHandler(BookingsDbContext db, CoachAssignmentPolicy policy, IUnitOfWork<BookingsDbContext> uow)
    : ICommandHandler<AssignCoach, Result>
{
    public async Task<Result> Handle(AssignCoach cmd, CancellationToken ct)
    {
        var gymClass = await db.GymClasses.FindAsync([cmd.ClassId], ct);
        var coach = await db.Coaches.FindAsync([cmd.CoachId], ct);
        if (gymClass is null || coach is null)
            return Result.Failure(new Error("not_found", "Corso o istruttore inesistente"));

        var check = policy.CanAssign(coach, gymClass);
        if (check.IsFailure) return check;

        gymClass.AssignCoach(coach.Id);
        await uow.CommitAsync(ct);
        return Result.Success();
    }
}
